"""End-to-end pipeline orchestrator for clip generation"""

from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass
import asyncio
import logging

from clipper.config.manager import ConfigManager
from clipper.core.exceptions import ClipperError
from clipper.core.models import Transcript, ClipProposal, GeneratedClip
from clipper.processors.extractor import VideoExtractor
from clipper.processors.transcription import TranscriptionService
from clipper.agents.orchestrator import OrchestratorAgent
from clipper.agents.proposal_agent import ClipProposalAgent
from clipper.agents.qa_agent import QualityAssuranceAgent
from clipper.processors.video_processor import VideoProcessor
from clipper.processors.format_adapter import FormatAdapter
from clipper.processors.caption_generator import CaptionGenerator
from clipper.storage.manager import StorageManager


logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """Result from pipeline execution"""
    success: bool
    clips: List[GeneratedClip]
    transcript: Optional[Transcript]
    proposals: List[ClipProposal]
    approved_count: int
    total_proposals: int
    errors: List[str]
    
    @property
    def success_rate(self) -> float:
        """Success rate of generated clips"""
        if self.total_proposals == 0:
            return 0.0
        return len(self.clips) / self.total_proposals


@dataclass
class PipelineConfig:
    """Configuration for pipeline execution"""
    video_file: Path
    platform: str
    count: int
    output_dir: Path
    captions: bool = True
    word_level_captions: bool = False
    quality_threshold: float = 70.0
    use_cache: bool = True
    cleanup_intermediate: bool = True


class ClipGenerationPipeline:
    """
    End-to-end pipeline for generating video clips.
    
    This orchestrates the complete workflow:
    1. Audio extraction
    2. Transcription
    3. Content analysis
    4. Clip proposal generation
    5. Quality validation
    6. Video processing (cut, format, caption)
    """
    
    def __init__(
        self,
        config_manager: ConfigManager,
        storage: StorageManager,
        progress_callback: Optional[Callable[[str, int, int], None]] = None
    ):
        """
        Initialize pipeline.
        
        Args:
            config_manager: Configuration manager
            storage: Storage manager for caching
            progress_callback: Optional callback for progress updates (stage, current, total)
        """
        self.config = config_manager
        self.storage = storage
        self.progress_callback = progress_callback
        
        # Initialize components
        self.extractor = VideoExtractor(config_manager.config.processing)
        self.transcription_service = TranscriptionService(config_manager.config.api, storage)
        self.orchestrator = OrchestratorAgent(config_manager.config.api)
        self.proposal_agent = ClipProposalAgent(config_manager.config.api)
        self.qa_agent = QualityAssuranceAgent(config_manager.config.api)
        self.video_processor = VideoProcessor(config_manager.config.processing)
        self.format_adapter = FormatAdapter(config_manager.config.processing)
        self.caption_generator = CaptionGenerator(config_manager.config.processing)
        
        self.errors: List[str] = []
    
    def _report_progress(self, stage: str, current: int = 0, total: int = 100):
        """Report progress to callback if available"""
        if self.progress_callback:
            self.progress_callback(stage, current, total)
        logger.info(f"{stage}: {current}/{total}")
    
    async def run(self, pipeline_config: PipelineConfig) -> PipelineResult:
        """
        Run complete pipeline.
        
        Args:
            pipeline_config: Pipeline configuration
            
        Returns:
            PipelineResult with all generated clips and metadata
            
        Raises:
            ClipperError: If pipeline fails critically
        """
        self.errors = []
        generated_clips: List[GeneratedClip] = []
        
        # Ensure output directory exists
        pipeline_config.output_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            # Step 1: Extract audio
            self._report_progress("Extracting audio", 0, 6)
            audio_path = await self._extract_audio(pipeline_config.video_file)
            
            # Step 2: Transcribe
            self._report_progress("Transcribing video", 1, 6)
            transcript = await self._transcribe(audio_path, pipeline_config.use_cache)
            
            # Step 3: Analyze content
            self._report_progress("Analyzing content", 2, 6)
            analysis = await self._analyze_content(transcript)
            
            # Step 4: Generate proposals
            self._report_progress("Generating proposals", 3, 6)
            platform_config = self.config.get_platform_config(pipeline_config.platform)
            proposals = await self._generate_proposals(
                analysis,
                pipeline_config.count,
                pipeline_config.platform,
                platform_config
            )
            
            # Step 5: Validate proposals
            self._report_progress("Validating quality", 4, 6)
            approved_proposals = await self._validate_proposals(
                proposals,
                transcript,
                pipeline_config.quality_threshold
            )
            
            if len(approved_proposals) == 0:
                raise ClipperError(
                    f"No clips met quality threshold ({pipeline_config.quality_threshold}). "
                    "Try lowering the threshold."
                )
            
            # Step 6: Process clips
            self._report_progress("Processing clips", 5, 6)
            generated_clips = await self._process_clips(
                approved_proposals=approved_proposals,
                video_file=pipeline_config.video_file,
                transcript=transcript,
                platform=pipeline_config.platform,
                platform_config=platform_config,
                output_dir=pipeline_config.output_dir,
                captions=pipeline_config.captions,
                word_level_captions=pipeline_config.word_level_captions,
                cleanup_intermediate=pipeline_config.cleanup_intermediate
            )
            
            self._report_progress("Complete", 6, 6)
            
            return PipelineResult(
                success=True,
                clips=generated_clips,
                transcript=transcript,
                proposals=proposals,
                approved_count=len(approved_proposals),
                total_proposals=len(proposals),
                errors=self.errors
            )
            
        except ClipperError:
            raise
        except Exception as e:
            logger.exception("Pipeline failed with unexpected error")
            raise ClipperError(f"Pipeline failed: {str(e)}") from e
    
    async def _extract_audio(self, video_file: Path) -> Path:
        """Extract audio from video"""
        try:
            return await asyncio.to_thread(
                self.extractor.extract_audio,
                video_file
            )
        except Exception as e:
            raise ClipperError(f"Audio extraction failed: {str(e)}") from e
    
    async def _transcribe(self, audio_path: Path, use_cache: bool) -> Transcript:
        """Transcribe audio to text"""
        try:
            return await asyncio.to_thread(
                self.transcription_service.transcribe,
                audio_path,
                None,
                use_cache
            )
        except Exception as e:
            raise ClipperError(f"Transcription failed: {str(e)}") from e
    
    async def _analyze_content(self, transcript: Transcript):
        """Analyze content with all agents"""
        try:
            return await self.orchestrator.analyze_transcript(transcript)
        except Exception as e:
            raise ClipperError(f"Content analysis failed: {str(e)}") from e
    
    async def _generate_proposals(self, analysis, count: int, platform: str, platform_config) -> List[ClipProposal]:
        """Generate clip proposals"""
        try:
            return await asyncio.to_thread(
                self.proposal_agent.generate_proposals,
                analysis,
                count,
                platform
            )
        except Exception as e:
            raise ClipperError(f"Proposal generation failed: {str(e)}") from e
    
    async def _validate_proposals(
        self,
        proposals: List[ClipProposal],
        transcript: Transcript,
        quality_threshold: float
    ) -> List[ClipProposal]:
        """Validate clip proposals"""
        try:
            validations = await asyncio.to_thread(
                self.qa_agent.validate_proposals,
                proposals,
                transcript
            )
            
            approved = await asyncio.to_thread(
                self.qa_agent.get_approved_proposals,
                proposals,
                validations
            )
            
            return approved
        except Exception as e:
            raise ClipperError(f"Quality validation failed: {str(e)}") from e
    
    async def _process_clips(
        self,
        approved_proposals: List[ClipProposal],
        video_file: Path,
        transcript: Transcript,
        platform: str,
        platform_config,
        output_dir: Path,
        captions: bool,
        word_level_captions: bool,
        cleanup_intermediate: bool
    ) -> List[GeneratedClip]:
        """Process all approved clips"""
        
        generated_clips = []
        
        # Process clips concurrently (with semaphore to limit parallelism)
        semaphore = asyncio.Semaphore(2)  # Process 2 clips at a time
        
        async def process_single_clip(idx: int, proposal: ClipProposal):
            async with semaphore:
                try:
                    clip = await self._process_single_clip(
                        idx=idx,
                        proposal=proposal,
                        video_file=video_file,
                        transcript=transcript,
                        platform=platform,
                        platform_config=platform_config,
                        output_dir=output_dir,
                        captions=captions,
                        word_level_captions=word_level_captions,
                        cleanup_intermediate=cleanup_intermediate
                    )
                    return clip
                except Exception as e:
                    error_msg = f"Failed to process clip {idx+1}: {str(e)}"
                    logger.error(error_msg)
                    self.errors.append(error_msg)
                    return None
        
        # Process all clips
        tasks = [
            process_single_clip(idx, proposal)
            for idx, proposal in enumerate(approved_proposals)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Collect successful clips
        for result in results:
            if result and not isinstance(result, Exception):
                generated_clips.append(result)
        
        return generated_clips
    
    async def _process_single_clip(
        self,
        idx: int,
        proposal: ClipProposal,
        video_file: Path,
        transcript: Transcript,
        platform: str,
        platform_config,
        output_dir: Path,
        captions: bool,
        word_level_captions: bool,
        cleanup_intermediate: bool
    ) -> GeneratedClip:
        """Process a single clip"""
        
        clip_name = f"clip_{idx+1:03d}_{platform}"
        
        # Get transcript segments for this clip (include overlapping segments)
        original_segments = [
            seg for seg in transcript.segments
            if (seg.start_time < proposal.end_time and seg.end_time > proposal.start_time)
        ]
        
        # Create copies and adjust times to be relative to clip start
        clip_segments = []
        if original_segments:
            clip_offset = proposal.start_time
            for seg in original_segments:
                # Create a copy of the segment
                from copy import deepcopy
                seg_copy = deepcopy(seg)
                # Clip segment times to clip boundaries and make relative to clip start
                seg_copy.start_time = max(0, seg.start_time - clip_offset)
                seg_copy.end_time = min(proposal.end_time - proposal.start_time, seg.end_time - clip_offset)
                clip_segments.append(seg_copy)
        
        # Step 1: Cut clip
        raw_clip_path = output_dir / f"{clip_name}_raw.mp4"
        await asyncio.to_thread(
            self.video_processor.cut_clip,
            video_file,
            proposal.start_time,
            proposal.end_time,
            raw_clip_path,
            True  # add_padding
        )
        
        # Step 2: Format for platform
        formatted_clip_path = output_dir / f"{clip_name}_formatted.mp4"
        await asyncio.to_thread(
            self.format_adapter.format_for_platform,
            raw_clip_path,
            platform,
            formatted_clip_path,
            platform_config
        )
        
        # Step 3: Add captions (optional)
        if captions and clip_segments:
            final_clip_path = output_dir / f"{clip_name}_final.mp4"
            await asyncio.to_thread(
                self.caption_generator.add_captions_with_style,
                formatted_clip_path,
                clip_segments,
                final_clip_path,
                platform,
                word_level_captions
            )
            
            # Cleanup intermediate files
            if cleanup_intermediate:
                raw_clip_path.unlink(missing_ok=True)
                formatted_clip_path.unlink(missing_ok=True)
        else:
            # Rename formatted as final
            final_clip_path = output_dir / f"{clip_name}_final.mp4"
            formatted_clip_path.rename(final_clip_path)
            if cleanup_intermediate:
                raw_clip_path.unlink(missing_ok=True)
        
        # Create GeneratedClip object
        return GeneratedClip(
            clip_id=proposal.clip_id,
            proposal=proposal,
            file_path=str(final_clip_path),
            platform=platform,
            metadata={
                "title": proposal.title,
                "description": proposal.description,
                "duration": proposal.duration,
                "score": proposal.scores.composite_score,
                "start_time": proposal.start_time,
                "end_time": proposal.end_time
            }
        )
