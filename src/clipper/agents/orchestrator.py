"""Orchestrator Agent - Coordinates all analysis agents"""

import asyncio
from typing import Optional

from clipper.core.models import AnalysisResult, Transcript
from clipper.agents.content_agent import ContentAnalysisAgent
from clipper.agents.emotion_agent import EmotionDetectionAgent
from clipper.agents.topic_agent import TopicSegmentationAgent
from clipper.agents.engagement_agent import EngagementHookAgent


class OrchestratorAgent:
    """
    Coordinates all analysis agents and aggregates results.
    
    This agent:
    1. Runs all analysis agents in parallel for speed
    2. Aggregates results from each agent
    3. Provides comprehensive analysis to proposal agent
    
    Running agents in parallel significantly reduces total processing time.
    """
    
    def __init__(self, config):
        """
        Initialize orchestrator with all analysis agents
        
        Args:
            config: APIConfig instance
        """
        self.config = config
        self.content_agent = ContentAnalysisAgent(config)
        self.emotion_agent = EmotionDetectionAgent(config)
        self.topic_agent = TopicSegmentationAgent(config)
        self.engagement_agent = EngagementHookAgent(config)
    
    async def analyze_transcript(self, transcript: Transcript) -> AnalysisResult:
        """
        Coordinate all analysis agents in parallel
        
        This runs all four analysis agents simultaneously to minimize
        total processing time. Each agent analyzes the same transcript
        from its own perspective.
        
        Args:
            transcript: Full transcript to analyze
            
        Returns:
            AnalysisResult containing aggregated results from all agents
            
        Raises:
            Exception: If any agent fails (after retries)
        """
        # Run agents in parallel using asyncio
        tasks = [
            asyncio.to_thread(self.content_agent.analyze, transcript),
            asyncio.to_thread(self.emotion_agent.analyze, transcript),
            asyncio.to_thread(self.topic_agent.analyze, transcript),
            asyncio.to_thread(self.engagement_agent.analyze, transcript)
        ]
        
        # Wait for all agents to complete
        results = await asyncio.gather(*tasks)
        
        # Aggregate results
        return AnalysisResult(
            content_moments=results[0],
            emotional_moments=results[1],
            topic_segments=results[2],
            engagement_hooks=results[3],
            transcript=transcript
        )
    
    def analyze_transcript_sync(self, transcript: Transcript) -> AnalysisResult:
        """
        Synchronous wrapper for analyze_transcript
        
        Use this when not in an async context. It still runs agents
        in parallel using asyncio.run().
        
        Args:
            transcript: Full transcript to analyze
            
        Returns:
            AnalysisResult containing aggregated results from all agents
        """
        return asyncio.run(self.analyze_transcript(transcript))
