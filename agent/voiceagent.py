"""Stage 3 local voice runner: microphone -> STT -> StockIT agent -> TTS -> speaker."""

import asyncio
import logging
import re
import time
from difflib import SequenceMatcher

# Suppress noisy debug messages from pipecat's TTS context tracking
logging.getLogger("pipecat.services.tts_service").setLevel(logging.WARNING)

from pipecat.frames.frames import Frame, TranscriptionFrame, TTSSpeakFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.services.deepgram.tts import DeepgramTTSService
from pipecat.transports.local.audio import LocalAudioTransport, LocalAudioTransportParams
from pipecat.workers.runner import WorkerRunner

from agent.config import (
    DEEPGRAM_API_KEY,
    DEEPGRAM_STT_MODEL,
    DEEPGRAM_TTS_VOICE,
)
from agent.llm_client import LLMClient
from agent.mcp_client import MCPRuntime
from agent.orchestrator import StockITAgent


GREETING = "Hi, I am StockIT. How can I help?"


def _prepare_tts_text(text: str) -> str:
    """Make assistant text friendlier for speech synthesis."""
    text = re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\bRs\.?\s*", "rupees ", text, flags=re.IGNORECASE)
    text = text.replace("\u20b9", "rupees ")
    text = re.sub(r"\bINR\s*", "rupees ", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


class StockITPipecatProcessor(FrameProcessor):
    """Turns final STT transcripts into StockIT replies, then sends them to TTS."""

    def __init__(self, agent: StockITAgent):
        super().__init__()
        self.agent = agent
        self._busy = False
        self._ignore_until = 0.0
        self._last_user_text = ""
        self._last_user_at = 0.0
        self._last_agent_text = ""

    async def speak(self, text: str):
        speech_text = _prepare_tts_text(text)
        self._remember_agent_speech(speech_text)
        await self.push_frame(TTSSpeakFrame(speech_text))

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)

        if isinstance(frame, TranscriptionFrame):
            text = frame.text.strip()
            if not text:
                return
            if self._should_ignore_transcript(text):
                print(f"  [voice ignored] {text}")
                return

            print(f"\nYou said: {text}")

            self._busy = True
            try:
                reply = await self.agent.respond(text)
                print(f"Agent: {reply}\n")

                await self.speak(reply)
            finally:
                self._busy = False
            return

        await self.push_frame(frame, direction)

    def _should_ignore_transcript(self, text: str) -> bool:
        now = time.monotonic()
        normalized = self._normalize(text)

        if now < self._ignore_until:
            return True
        if self._busy:
            return True
        if not normalized:
            return True
        if normalized == self._last_user_text and now - self._last_user_at < 6:
            return True
        if self._looks_like_agent_echo(normalized):
            return True

        self._last_user_text = normalized
        self._last_user_at = now
        return False

    def _remember_agent_speech(self, text: str):
        self._last_agent_text = self._normalize(text)

        # Local speaker audio can leak back into the microphone. This short
        # cooldown blocks the bot from answering its own TTS output.
        word_count = max(1, len(text.split()))
        estimated_seconds = min(10.0, 1.2 + (word_count * 0.32))
        self._ignore_until = time.monotonic() + estimated_seconds

    def _looks_like_agent_echo(self, normalized_text: str) -> bool:
        if not self._last_agent_text:
            return False
        if normalized_text in self._last_agent_text:
            return True
        if self._last_agent_text in normalized_text:
            return True
        return SequenceMatcher(None, normalized_text, self._last_agent_text).ratio() > 0.72

    @staticmethod
    def _normalize(text: str) -> str:
        text = _prepare_tts_text(text).lower()
        text = re.sub(r"[^a-z0-9 ]+", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()


async def main():
    if not DEEPGRAM_API_KEY:
        raise ValueError("DEEPGRAM_API_KEY is missing. Add it to .env.")

    async with MCPRuntime() as mcp:
        llm = LLMClient()
        agent = StockITAgent(mcp=mcp, llm=llm)

        transport = LocalAudioTransport(
            LocalAudioTransportParams(
                audio_in_enabled=True,
                audio_out_enabled=True,
                audio_in_sample_rate=16000,
                audio_out_sample_rate=24000,
            )
        )

        stt = DeepgramSTTService(
            api_key=DEEPGRAM_API_KEY,
            settings=DeepgramSTTService.Settings(
                model=DEEPGRAM_STT_MODEL,
                language="en",
                punctuate=True,
                smart_format=True,
                interim_results=False,
                endpointing=300,
                # Boost recognition of brand names that STT commonly mishears
                # keyterm= is the nova-3 replacement for the deprecated keywords= param
                keyterm=[
                    "lays", "balaji", "kurkure", "maggi", "yippee",
                    "amul", "sprite", "pepsi", "parle", "coca",
                ],
            ),
        )

        stockit = StockITPipecatProcessor(agent)

        tts = DeepgramTTSService(
            api_key=DEEPGRAM_API_KEY,
            settings=DeepgramTTSService.Settings(
                voice=DEEPGRAM_TTS_VOICE,
            ),
        )

        pipeline = Pipeline(
            [
                transport.input(),
                stt,
                stockit,
                tts,
                transport.output(),
            ]
        )

        task = PipelineWorker(
            pipeline,
            params=PipelineParams(
                allow_interruptions=True,
                enable_metrics=False,
                enable_usage_metrics=False,
            ),
        )

        print("StockIT voice agent is running.")
        print("Use headphones if possible to reduce speaker-to-mic echo.")
        print("Speak into your microphone. Press Ctrl+C to stop.\n")

        async def send_greeting():
            await asyncio.sleep(1.5)
            await stockit.speak(GREETING)

        asyncio.create_task(send_greeting())

        runner = WorkerRunner()
        await runner.add_workers(task)
        await runner.run()


if __name__ == "__main__":
    asyncio.run(main())
