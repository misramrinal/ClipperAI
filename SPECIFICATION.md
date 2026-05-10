# Clipper - AI-Powered Video Clip Generation System
## Technical Specification Document v1.0

---

## Table of Contents
1. [Executive Summary](#1-executive-summary)
2. [System Architecture](#2-system-architecture)
3. [Functional Requirements](#3-functional-requirements)
4. [Technical Stack](#4-technical-stack)
5. [Agent Orchestration Design](#5-agent-orchestration-design)
6. [Data Flow Architecture](#6-data-flow-architecture)
7. [Clip Selection Algorithm](#7-clip-selection-algorithm)
8. [Clip Selection Metrics](#8-clip-selection-metrics)
9. [LLM-Powered NLP Pipeline](#9-llm-powered-nlp-pipeline)
10. [CLI Interface Design](#10-cli-interface-design)
11. [Platform-Specific Formatting](#11-platform-specific-formatting)
12. [File Structure & Outputs](#12-file-structure--outputs)
13. [Performance Considerations](#13-performance-considerations)
14. [Quality Assurance](#14-quality-assurance)
15. [Implementation Phases](#15-implementation-phases)
16. [Future Enhancements](#16-future-enhancements)

---

## 1. Executive Summary

### 1.1 Problem Statement
Content creators face significant challenges in repurposing long-form video content (podcasts, lectures, interviews, livestreams) into engaging short-form clips for social media platforms. Manual editing is:
- Time-consuming (hours per video)
- Requires expertise in video editing
- Difficult to identify the most engaging moments
- Inconsistent in quality and timing

### 1.2 Solution Overview
**Clipper** is an AI-powered CLI tool that automatically transforms long-form videos into platform-optimized short-form clips using:
- Open-source Whisper (faster-whisper) for local, private transcription
- Google Gemini-powered content analysis and understanding
- Multi-agent AI system for intelligent clip selection
- Automated video editing and platform-specific formatting using FFmpeg
- Runs entirely on localhost - your data never leaves your machine (except Gemini API calls)

### 1.3 Key Capabilities
- **Intelligent Content Understanding**: Uses LLM prompts to analyze transcript semantics, emotions, and engagement potential
- **Context-Aware Clip Generation**: Ensures clips are self-contained and contextually complete
- **Multi-Metric Scoring**: Evaluates clips on virality, completeness, engagement, and content density
- **Platform Optimization**: Auto-formats for Instagram Reels, YouTube Shorts, and TikTok
- **Batch Processing**: Process multiple videos with consistent quality

### 1.4 Target Platforms
- **Instagram Reels**: 9:16 aspect ratio, 15-90 seconds, caption-heavy
- **YouTube Shorts**: 9:16 aspect ratio, up to 60 seconds, educational focus
- **TikTok**: 9:16 aspect ratio, 15-60 seconds, trend-aligned

---

## 2. System Architecture

### 2.1 High-Level Architecture

Clipper uses a **multi-agent architecture** where specialized AI agents collaborate through an orchestrator to analyze, score, and generate clips.

```mermaid
flowchart TB
    Input[Long-form Video Input]
    
    subgraph preprocessing [Preprocessing Layer]
        VideoExtractor[Video/Audio Extractor]
        Transcriber[ASR Transcription Service]
    end
    
    subgraph analysis [LLM-Powered Analysis Layer]
        ContentAnalyzer[Content Analysis Agent]
        SentimentAnalyzer[Sentiment/Emotion Agent]
        TopicDetector[Topic Shift Detector]
        EngagementAnalyzer[Engagement Hook Analyzer]
    end
    
    subgraph clipGeneration [Clip Generation Layer]
        OrchestratorAgent[Orchestrator Agent]
        ClipProposer[Clip Proposal Agent]
        QualityScorer[Quality Scoring Agent]
    end
    
    subgraph postprocessing [Post-processing Layer]
        VideoProcessor[Video Cutting Engine]
        FormatAdapter[Platform Format Adapter]
        CaptionGenerator[Caption Generator]
    end
    
    Output[Short-form Clips + Metadata]
    
    Input --> VideoExtractor
    VideoExtractor --> Transcriber
    Transcriber --> ContentAnalyzer
    Transcriber --> SentimentAnalyzer
    Transcriber --> TopicDetector
    Transcriber --> EngagementAnalyzer
    
    ContentAnalyzer --> OrchestratorAgent
    SentimentAnalyzer --> OrchestratorAgent
    TopicDetector --> OrchestratorAgent
    EngagementAnalyzer --> OrchestratorAgent
    
    OrchestratorAgent --> ClipProposer
    ClipProposer --> QualityScorer
    QualityScorer --> VideoProcessor
    VideoProcessor --> FormatAdapter
    FormatAdapter --> CaptionGenerator
    CaptionGenerator --> Output
```

### 2.2 Component Responsibilities

#### Preprocessing Layer
- **Video/Audio Extractor**: Extracts audio stream from video files using FFmpeg (open source)
- **ASR Transcription Service**: Generates word-level timestamped transcripts using faster-whisper (local, open-source Whisper implementation)

#### LLM-Powered Analysis Layer
All analysis is performed using carefully crafted LLM prompts sent to Google Gemini:
- **Content Analysis Agent**: Identifies key statements, facts, and important moments
- **Sentiment/Emotion Agent**: Detects emotional peaks, valleys, and tonal shifts
- **Topic Shift Detector**: Identifies when the conversation changes topics
- **Engagement Hook Analyzer**: Finds questions, cliffhangers, controversial statements

#### Clip Generation Layer
- **Orchestrator Agent**: Master agent that receives full context and coordinates all specialized agents
- **Clip Proposal Agent**: Generates ranked clip candidates with reasoning
- **Quality Scoring Agent**: Validates and scores clips against defined metrics

#### Post-processing Layer
- **Video Cutting Engine**: Precisely cuts video segments using FFmpeg
- **Platform Format Adapter**: Resizes and reformats for target platforms
- **Caption Generator**: Burns captions into video or generates SRT files

### 2.3 Design Principles

1. **Agent-Based Intelligence**: Each agent is a specialized LLM prompt with specific responsibilities
2. **Context-First**: The orchestrator has full transcript context to make informed decisions
3. **Metric-Driven**: Every clip is scored on multiple dimensions
4. **Modular**: Each component can be upgraded or replaced independently
5. **Platform-Agnostic Core**: Platform-specific logic isolated in formatting layer

---

## 3. Functional Requirements

### 3.1 Core Features

#### FR-1: Video Input & Processing
- **FR-1.1**: Accept video files in MP4, MOV, AVI, MKV formats
- **FR-1.2**: Support videos from 5 minutes to 4 hours in duration
- **FR-1.3**: Extract audio stream for transcription (mono/stereo support)
- **FR-1.4**: Maintain original video quality during processing

#### FR-2: Transcription & Alignment
- **FR-2.1**: Generate accurate word-level transcripts with timestamps
- **FR-2.2**: Support multiple languages (English primary, expandable)
- **FR-2.3**: Handle overlapping speech and background noise
- **FR-2.4**: Cache transcription results to avoid re-processing

#### FR-3: Content Analysis (LLM-Powered)
- **FR-3.1**: Identify semantic boundaries and complete thoughts
- **FR-3.2**: Detect emotional peaks and engagement moments
- **FR-3.3**: Recognize topic transitions and subject changes
- **FR-3.4**: Score content for virality potential
- **FR-3.5**: Identify hooks (questions, controversial statements, surprises)

#### FR-4: Clip Generation
- **FR-4.1**: Generate clips of configurable duration (15-90 seconds)
- **FR-4.2**: Ensure clips are contextually complete (no mid-sentence cuts)
- **FR-4.3**: Produce 3-10 clips per video (configurable)
- **FR-4.4**: Include 0.5-1 second padding at boundaries for smooth transitions
- **FR-4.5**: Avoid overlapping clips by default

#### FR-5: Platform Formatting
- **FR-5.1**: Convert landscape videos to 9:16 portrait format
- **FR-5.2**: Apply smart cropping (keep speaker centered)
- **FR-5.3**: Generate platform-specific metadata
- **FR-5.4**: Enforce platform duration limits
- **FR-5.5**: Add auto-generated captions with customizable styling

#### FR-6: Output & Export
- **FR-6.1**: Export clips as MP4 files (H.264 video, AAC audio)
- **FR-6.2**: Generate JSON metadata file with timestamps and scores
- **FR-6.3**: Create SRT caption files
- **FR-6.4**: Organize outputs in structured directories
- **FR-6.5**: Provide progress reporting during processing

### 3.2 Non-Functional Requirements

#### NFR-1: Performance
- Process 1-hour video in under 10 minutes (with API latency)
- Support batch processing of multiple videos
- Cache intermediate results (transcripts, analysis)

#### NFR-2: Quality
- Clip selection accuracy: >80% of clips should be high-quality
- Audio-video sync accuracy: <50ms drift
- Platform compliance: 100% adherence to platform specs

#### NFR-3: Usability
- Simple CLI interface with sensible defaults
- Clear progress indicators and error messages
- Configuration via JSON/YAML files

#### NFR-4: Reliability
- Graceful handling of API failures with retries
- Resume capability for interrupted jobs
- Validation of all inputs and outputs

---

## 4. Technical Stack

### 4.1 Core Technologies

#### Programming Language
- **Python 3.10+**: Primary language for all components
  - Rich ecosystem for video/audio processing
  - Excellent LLM API support
  - Strong CLI libraries

#### CLI Framework
- **Typer**: Modern Python CLI framework (open source)
  - Type hints for automatic validation
  - Rich terminal output support
  - Intuitive command structure

#### Video/Audio Processing
- **FFmpeg**: Industry-standard multimedia framework (open source)
  - Video/audio extraction
  - Format conversion
  - Trimming and cutting
  - 100% open source, no licensing costs
- **ffmpeg-python**: Python bindings for FFmpeg (open source)
- **PyAV**: Alternative for advanced video manipulation (open source)

#### AI/ML Services
- **faster-whisper**: Local speech-to-text transcription (open source)
  - CTranslate2-based implementation of OpenAI Whisper
  - 4x faster than openai-whisper
  - Lower memory usage
  - Word-level timestamps
  - Runs completely locally (no API, no internet for transcription)
  - Supports CUDA GPU acceleration
  - Multiple model sizes: tiny, base, small, medium, large-v2, large-v3
- **Google Gemini API**: All NLP and content analysis
  - Gemini-1.5-Pro: Most capable, best quality
  - Gemini-1.5-Flash: Faster, cheaper, still excellent quality
  - Semantic understanding
  - Emotion detection
  - Clip scoring and selection
  - Agent orchestration
  - Free tier available with generous limits

#### Data Storage
- **SQLite**: Local database for job metadata (open source)
  - Job history
  - Transcript cache
  - Clip metadata
  - Built into Python, no separate installation
- **File System**: Video and output storage (local only)

#### Supporting Libraries (All Open Source)
- **Pydantic**: Data validation and settings management
- **Rich**: Beautiful terminal output and progress bars
- **python-dotenv**: Environment configuration
- **google-generativeai**: Official Gemini Python client
- **torch** (optional): PyTorch for GPU-accelerated transcription
- **pyyaml**: YAML configuration file parsing

### 4.2 Development Tools (All Open Source)
- **pip/venv**: Dependency management (built into Python)
- **pytest**: Testing framework
- **black**: Code formatting
- **ruff**: Fast Python linter
- **mypy**: Static type checking

### 4.3 External Dependencies
- **Google Gemini API**: Requires free API key (get at ai.google.dev)
- **FFmpeg**: Must be installed on system (open source, free)
- **Optional - CUDA/cuDNN**: For GPU-accelerated transcription (NVIDIA GPUs only)

### 4.4 Why This Stack?

#### Cost-Effective
- Transcription is FREE (runs locally)
- Gemini API is very affordable (~$0.10-0.15 per hour of video)
- 90% cost reduction vs OpenAI APIs
- Free tier available for testing

#### Privacy-Focused
- Video content never uploaded (only transcription happens locally)
- Audio never leaves your machine
- Only text transcripts sent to Gemini for analysis

#### Performance
- faster-whisper is 4x faster than original Whisper
- GPU support for even faster transcription (5-10x speedup)
- Gemini-1.5-Flash is extremely fast

#### Open Source
- All core components are open source except Gemini API
- Can be modified and extended
- No vendor lock-in for video processing
- Community support

---

## 5. Agent Orchestration Design

### 5.1 Agent-Based Architecture Philosophy

Clipper uses **LLM-powered agents** where each agent is a specialized prompt designed for a specific analysis task. All agents communicate through the **Orchestrator Agent**, which maintains full context.

### 5.2 Agent Definitions

#### 5.2.1 Orchestrator Agent (Master)

**Role**: Coordinates all specialized agents and makes final clip selection decisions.

**Responsibilities**:
- Receive full video transcript with timestamps
- Dispatch analysis tasks to specialized agents
- Synthesize insights from multiple agents
- Make final clip selection based on aggregated scores
- Ensure clips meet quality and platform requirements

**LLM Prompt Structure**:
```
You are the Orchestrator Agent for a video clip generation system.

Context:
- Video Title: {title}
- Duration: {duration}
- Target Platform: {platform}
- Desired Clip Count: {count}
- Full Transcript: {transcript_with_timestamps}

Your task:
1. Analyze the overall video structure and themes
2. Coordinate with specialized agents to analyze content
3. Select the {count} best clips that are:
   - Contextually complete
   - Highly engaging
   - Platform-appropriate
   - Non-overlapping

Output Format: JSON with clip proposals including start_time, end_time, reasoning, and scores.
```

#### 5.2.2 Content Analysis Agent

**Role**: Identify key statements, important facts, and valuable content moments.

**LLM Prompt**:
```
You are a Content Analysis Agent. Analyze this transcript and identify moments of high information density and importance.

Transcript: {transcript_segment}

Identify:
1. Key statements or quotes that stand out
2. Important facts or statistics
3. Novel or surprising information
4. Actionable insights or advice
5. Memorable analogies or explanations

For each moment, provide:
- Timestamp range
- Content summary
- Importance score (0-10)
- Why it's valuable

Output: JSON array of content moments
```

#### 5.2.3 Sentiment/Emotion Agent

**Role**: Detect emotional peaks, valleys, and tonal shifts.

**LLM Prompt**:
```
You are an Emotion Detection Agent. Analyze this transcript for emotional content and tonal shifts.

Transcript: {transcript_segment}

Identify:
1. Emotional peaks (excitement, enthusiasm, passion)
2. Emotional valleys (concern, worry, sadness)
3. Surprising reactions or emotional shifts
4. Humor or laughter-inducing moments
5. Dramatic or intense moments

For each moment, provide:
- Timestamp range
- Emotion type and intensity (0-10)
- Expected audience reaction
- Virality potential (0-10)

Output: JSON array of emotional moments
```

#### 5.2.4 Topic Shift Detector Agent

**Role**: Identify when conversation changes topics or subjects.

**LLM Prompt**:
```
You are a Topic Modeling Agent. Identify topic boundaries in this transcript.

Full Transcript: {full_transcript}

Identify:
1. Major topic transitions
2. Sub-topic discussions
3. Tangents and returns to main topic
4. Topic coherence scores for each segment

For each topic segment, provide:
- Start timestamp
- End timestamp
- Topic summary (1-2 sentences)
- Coherence score (0-10)
- Whether it's self-contained

Output: JSON array of topic segments
```

#### 5.2.5 Engagement Hook Analyzer Agent

**Role**: Find questions, cliffhangers, and engagement triggers.

**LLM Prompt**:
```
You are an Engagement Hook Analyzer. Find moments that would hook viewers on social media.

Transcript: {transcript_segment}

Identify:
1. Questions (rhetorical or direct)
2. Cliffhangers or unresolved tension
3. Controversial or polarizing statements
4. Pattern interrupts or surprises
5. Call-to-actions or challenges
6. Relatable problems or frustrations

For each hook, provide:
- Timestamp
- Hook type
- Engagement potential (0-10)
- Expected behavior (comment, share, save)

Output: JSON array of engagement hooks
```

#### 5.2.6 Clip Proposal Agent

**Role**: Generate specific clip candidates with reasoning.

**LLM Prompt**:
```
You are a Clip Proposal Agent. Based on all analysis data, propose specific clips.

Context:
- Target Platform: {platform}
- Clip Duration: {min_duration}-{max_duration} seconds
- Desired Count: {count}

Analysis Data:
- Content moments: {content_analysis}
- Emotional moments: {emotion_analysis}
- Topic segments: {topic_segments}
- Engagement hooks: {engagement_hooks}

For each clip proposal, provide:
- Start time (seconds)
- End time (seconds)
- Title/description
- Why this clip will perform well
- Target audience
- Composite score (0-100)

Ensure clips:
- Are contextually complete (full thoughts)
- Don't overlap
- Start and end at natural boundaries
- Include setup and payoff

Output: JSON array of clip proposals, ranked by score
```

#### 5.2.7 Quality Assurance Agent

**Role**: Validate proposed clips against quality criteria.

**LLM Prompt**:
```
You are a Quality Assurance Agent. Validate these clip proposals.

Clip Proposals: {clip_proposals}
Full Transcript: {transcript}

For each clip, verify:
1. Completeness: Does it start and end at sentence boundaries?
2. Context: Can it be understood without prior context?
3. Duration: Is it within platform limits?
4. Engagement: Does it have a clear hook or payoff?
5. Quality: Is the content valuable/entertaining?

For each clip, provide:
- Pass/Fail for each criterion
- Overall quality score (0-100)
- Suggested improvements (if any)
- Approval recommendation

Output: JSON array of validation results
```

### 5.3 Agent Communication Flow

```mermaid
sequenceDiagram
    participant Orchestrator
    participant ContentAgent
    participant EmotionAgent
    participant TopicAgent
    participant EngagementAgent
    participant ProposalAgent
    participant QAAgent
    
    Orchestrator->>ContentAgent: Analyze content importance
    Orchestrator->>EmotionAgent: Detect emotional moments
    Orchestrator->>TopicAgent: Identify topic boundaries
    Orchestrator->>EngagementAgent: Find engagement hooks
    
    ContentAgent-->>Orchestrator: Content moments + scores
    EmotionAgent-->>Orchestrator: Emotion peaks + scores
    TopicAgent-->>Orchestrator: Topic segments
    EngagementAgent-->>Orchestrator: Engagement hooks
    
    Orchestrator->>ProposalAgent: Generate clip proposals
    ProposalAgent-->>Orchestrator: Ranked clip candidates
    
    Orchestrator->>QAAgent: Validate proposals
    QAAgent-->>Orchestrator: Validation results
    
    Orchestrator->>Orchestrator: Select final clips
```

### 5.4 Agent Configuration

Each agent can be configured with:
- **Temperature**: LLM creativity (0.0-1.0)
- **Max Tokens**: Response length limit
- **Model**: GPT-4, GPT-4-turbo, etc.
- **Retry Logic**: Max attempts and backoff strategy
- **Caching**: Whether to cache results

Default configuration:
```json
{
  "orchestrator": {
    "model": "gemini-1.5-pro",
    "temperature": 0.3,
    "max_tokens": 4000
  },
  "analysis_agents": {
    "model": "gemini-1.5-pro",
    "temperature": 0.5,
    "max_tokens": 2000
  },
  "proposal_agent": {
    "model": "gemini-1.5-pro",
    "temperature": 0.7,
    "max_tokens": 3000
  },
  "qa_agent": {
    "model": "gemini-1.5-pro",
    "temperature": 0.2,
    "max_tokens": 2000
  }
}
```

**For faster/cheaper processing, use Gemini-1.5-Flash**:
```json
{
  "model": "gemini-1.5-flash"
}
```

---

## 6. Data Flow Architecture

### 6.1 End-to-End Processing Flow

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant VideoProcessor
    participant TranscriptionService
    participant Orchestrator
    participant AnalysisAgents
    participant ClipGenerator
    participant OutputFormatter
    
    User->>CLI: clipper generate video.mp4 --platform instagram
    CLI->>CLI: Validate inputs
    CLI->>VideoProcessor: Extract audio
    VideoProcessor-->>CLI: audio.wav
    
    CLI->>TranscriptionService: Transcribe audio
    TranscriptionService-->>CLI: Timestamped transcript
    
    CLI->>Orchestrator: Process transcript
    Orchestrator->>AnalysisAgents: Parallel analysis
    
    par Content Analysis
        AnalysisAgents->>AnalysisAgents: Content importance
    and Emotion Analysis
        AnalysisAgents->>AnalysisAgents: Emotion detection
    and Topic Analysis
        AnalysisAgents->>AnalysisAgents: Topic segmentation
    and Engagement Analysis
        AnalysisAgents->>AnalysisAgents: Hook detection
    end
    
    AnalysisAgents-->>Orchestrator: Aggregated analysis
    Orchestrator->>Orchestrator: Generate & validate clips
    Orchestrator-->>CLI: Clip proposals (timestamps)
    
    CLI->>ClipGenerator: Cut clips from video
    ClipGenerator-->>CLI: Raw clip files
    
    CLI->>OutputFormatter: Format for platform
    OutputFormatter-->>CLI: Formatted clips + metadata
    
    CLI-->>User: Clips saved to output/
```

### 6.2 Data Models

#### 6.2.1 Transcript Data Model

```python
class Word:
    text: str
    start_time: float  # seconds
    end_time: float
    confidence: float

class Transcript:
    video_id: str
    language: str
    duration: float
    words: List[Word]
    segments: List[TranscriptSegment]  # sentence-level groupings

class TranscriptSegment:
    start_time: float
    end_time: float
    text: str
    words: List[Word]
```

#### 6.2.2 Analysis Result Models

```python
class ContentMoment:
    timestamp_range: Tuple[float, float]
    summary: str
    importance_score: float  # 0-10
    content_type: str  # "fact", "quote", "insight", "advice"
    reasoning: str

class EmotionalMoment:
    timestamp_range: Tuple[float, float]
    emotion_type: str  # "excitement", "humor", "intensity", etc.
    intensity: float  # 0-10
    virality_potential: float  # 0-10
    reasoning: str

class TopicSegment:
    start_time: float
    end_time: float
    topic_summary: str
    coherence_score: float  # 0-10
    is_self_contained: bool

class EngagementHook:
    timestamp: float
    hook_type: str  # "question", "cliffhanger", "controversy", etc.
    engagement_potential: float  # 0-10
    expected_behavior: str  # "comment", "share", "save"
```

#### 6.2.3 Clip Models

```python
class ClipProposal:
    clip_id: str
    start_time: float
    end_time: float
    duration: float
    title: str
    description: str
    reasoning: str
    scores: ClipScores
    validation: ValidationResult

class ClipScores:
    virality_score: float  # 0-100
    completeness_score: float  # 0-100
    engagement_score: float  # 0-100
    content_density_score: float  # 0-100
    composite_score: float  # weighted average

class ValidationResult:
    is_complete: bool
    has_context: bool
    within_duration: bool
    has_engagement: bool
    overall_quality: float  # 0-100
    approved: bool
    feedback: str

class GeneratedClip:
    clip_id: str
    proposal: ClipProposal
    file_path: str
    platform: str
    metadata: ClipMetadata

class ClipMetadata:
    video_source: str
    transcript_excerpt: str
    captions: str
    suggested_title: str
    suggested_hashtags: List[str]
    processing_timestamp: datetime
```

### 6.3 File System Structure

```
clipper/
├── input/                      # User-provided videos
│   └── video.mp4
├── cache/                      # Intermediate results
│   ├── transcripts/
│   │   └── video_transcript.json
│   ├── audio/
│   │   └── video_audio.wav
│   └── analysis/
│       └── video_analysis.json
├── output/                     # Generated clips
│   └── video_20240507_120530/
│       ├── clips/
│       │   ├── clip_001.mp4
│       │   ├── clip_002.mp4
│       │   └── clip_003.mp4
│       ├── captions/
│       │   ├── clip_001.srt
│       │   ├── clip_002.srt
│       │   └── clip_003.srt
│       └── metadata.json
├── config/
│   ├── default_config.yaml
│   └── platform_presets.yaml
└── logs/
    └── clipper_20240507.log
```

---

## 7. Clip Selection Algorithm

### 7.1 Algorithm Overview

The clip selection algorithm is a multi-stage process that combines LLM-powered analysis with rule-based filtering:

```mermaid
flowchart TD
    Start[Full Transcript] --> Analysis[Multi-Agent Analysis]
    Analysis --> Candidates[Generate Candidate Clips]
    Candidates --> Boundaries[Refine Boundaries]
    Boundaries --> Scoring[Calculate Scores]
    Scoring --> Filtering[Apply Filters]
    Filtering --> Dedup[Deduplicate Overlaps]
    Dedup --> Ranking[Rank by Composite Score]
    Ranking --> Validation[Validate Top N]
    Validation --> Selection[Final Selection]
    Selection --> Output[Selected Clips]
```

### 7.2 Detailed Algorithm Steps

#### Step 1: Multi-Agent Analysis
```
Input: Full transcript with word-level timestamps
Process:
  1. Dispatch to Content Analysis Agent → content_moments[]
  2. Dispatch to Emotion Analysis Agent → emotional_moments[]
  3. Dispatch to Topic Detector Agent → topic_segments[]
  4. Dispatch to Engagement Hook Agent → engagement_hooks[]
Output: Aggregated analysis data
```

#### Step 2: Candidate Generation
```
Input: Aggregated analysis data, target clip duration range
Process:
  1. For each content_moment:
     - Expand to include full context (±5-10 seconds)
     - Ensure duration fits target range
     - Create candidate clip
  2. For each emotional_peak:
     - Include build-up and payoff
     - Create candidate clip
  3. For each engagement_hook:
     - Include setup and hook moment
     - Create candidate clip
  4. Merge overlapping candidates
Output: Initial candidate clips (typically 15-30 per video)
```

#### Step 3: Boundary Refinement
```
Input: Candidate clips with rough timestamps
Process:
  1. For each candidate:
     - Find nearest sentence boundary for start
     - Find nearest sentence boundary for end
     - Ensure no mid-word cuts
     - Add 0.5s padding at start and end
     - Verify duration still within range
Output: Refined candidate clips with precise boundaries
```

#### Step 4: Metric Scoring
```
Input: Refined candidates
Process:
  1. For each candidate:
     - Calculate virality_score (from emotion + hooks)
     - Calculate completeness_score (from topic coherence)
     - Calculate engagement_score (from hooks + questions)
     - Calculate content_density_score (from content moments)
     - Calculate composite_score (weighted average)
Output: Scored candidate clips
```

#### Step 5: Filtering & Deduplication
```
Input: Scored candidates
Process:
  1. Remove candidates below quality threshold (e.g., composite_score < 60)
  2. For overlapping clips:
     - If overlap > 50%, keep higher-scored clip
     - If overlap < 50%, keep both
  3. Remove clips that are too similar in content
Output: Filtered non-overlapping candidates
```

#### Step 6: Ranking & Selection
```
Input: Filtered candidates, desired clip count (N)
Process:
  1. Sort candidates by composite_score descending
  2. Select top N candidates
  3. Optionally diversify by topic (prevent all clips from same segment)
Output: Top N clip proposals
```

#### Step 7: Validation
```
Input: Top N proposals
Process:
  1. Send to Quality Assurance Agent
  2. For each clip:
     - Validate completeness
     - Validate context
     - Validate duration
     - Validate engagement potential
  3. If clip fails, select next highest-scored candidate
Output: Final N approved clips
```

### 7.3 Pseudocode Implementation

```python
def select_clips(transcript, config):
    # Step 1: Analysis
    analysis = orchestrator.analyze_transcript(transcript)
    
    # Step 2: Generate candidates
    candidates = []
    candidates += generate_from_content_moments(analysis.content_moments)
    candidates += generate_from_emotional_moments(analysis.emotional_moments)
    candidates += generate_from_engagement_hooks(analysis.engagement_hooks)
    
    # Step 3: Refine boundaries
    for candidate in candidates:
        candidate.refine_boundaries(transcript)
    
    # Step 4: Score
    for candidate in candidates:
        candidate.scores = calculate_all_scores(candidate, analysis)
    
    # Step 5: Filter and deduplicate
    candidates = filter_by_quality(candidates, threshold=config.quality_threshold)
    candidates = deduplicate_overlaps(candidates)
    
    # Step 6: Rank and select top N
    candidates = sorted(candidates, key=lambda c: c.composite_score, reverse=True)
    top_candidates = candidates[:config.desired_clip_count * 2]  # select extras
    
    # Step 7: Validate
    final_clips = qa_agent.validate_and_select(top_candidates, config.desired_clip_count)
    
    return final_clips
```

### 7.4 Edge Case Handling

| Edge Case | Handling Strategy |
|-----------|------------------|
| Very short video (<5 min) | Reduce minimum clip count, relax quality threshold |
| Monotone content (no emotion peaks) | Prioritize content density and insights |
| Multiple speakers | Use speaker diarization to keep clips focused on one speaker |
| Overlapping speech | Avoid these segments or include if critical |
| Long pauses/silence | Trim silence from clip boundaries |
| Background music | Preserve music in clips for context |
| Rapid topic changes | Create shorter clips (20-30s) with tight focus |

---

## 8. Clip Selection Metrics

### 8.1 Metric Definitions

All metrics are scored on a 0-100 scale for consistency.

#### 8.1.1 Virality Score

**Definition**: Likelihood of the clip being shared or going viral based on emotional impact and hook presence.

**Formula**:
```
virality_score = (
    0.4 * emotion_intensity_score +
    0.3 * hook_strength_score +
    0.2 * surprise_factor_score +
    0.1 * controversy_score
)
```

**Components**:
- **emotion_intensity_score**: Peak emotional intensity in clip (0-100)
  - Calculated from Emotion Agent's intensity ratings
  - Normalized across video
- **hook_strength_score**: Strength of engagement hooks (0-100)
  - Based on number and type of hooks (questions, cliffhangers)
  - Weighted by Engagement Agent's engagement_potential
- **surprise_factor_score**: Presence of unexpected information (0-100)
  - Pattern interrupts, plot twists, surprising facts
  - Identified by Content Agent as "novel" or "surprising"
- **controversy_score**: Polarizing or debate-worthy content (0-100)
  - Identified by Engagement Agent as "controversial"
  - Lower weight to avoid toxic content

**Calibration**: Scores above 70 indicate high viral potential.

#### 8.1.2 Completeness Score

**Definition**: Whether the clip is self-contained and contextually complete.

**Formula**:
```
completeness_score = (
    0.35 * semantic_coherence +
    0.25 * boundary_quality +
    0.20 * context_independence +
    0.20 * thought_completion
)
```

**Components**:
- **semantic_coherence**: Topic coherence within clip (0-100)
  - From Topic Agent's coherence_score
  - Clips should discuss one coherent topic
- **boundary_quality**: Clean start/end at sentence boundaries (0-100)
  - 100 if starts and ends at sentence boundaries
  - 50 if mid-sentence but at clause boundaries
  - 0 if cuts mid-word
- **context_independence**: Can be understood without prior context (0-100)
  - Evaluated by QA Agent
  - Checks for unresolved references, missing setup
- **thought_completion**: Full thoughts expressed, not cut off (0-100)
  - Ensures setup → payoff structure
  - No dangling questions or incomplete arguments

**Calibration**: Minimum threshold of 70 required for approval.

#### 8.1.3 Engagement Score

**Definition**: Potential to capture and hold viewer attention.

**Formula**:
```
engagement_score = (
    0.30 * hook_presence +
    0.25 * pacing_score +
    0.20 * question_usage +
    0.15 * emotional_variance +
    0.10 * cta_presence
)
```

**Components**:
- **hook_presence**: Strong opening hook in first 3 seconds (0-100)
  - Question, bold statement, or curiosity gap
  - Identified by Engagement Agent
- **pacing_score**: Content density and speaking pace (0-100)
  - Words per second (optimal: 2.5-3.5 wps)
  - Too slow (< 2 wps) or too fast (> 4 wps) penalized
- **question_usage**: Questions that engage viewer (0-100)
  - Rhetorical questions, direct questions to viewer
  - Multiple questions increase score
- **emotional_variance**: Changes in emotional tone (0-100)
  - Prevents monotone clips
  - Calculated from Emotion Agent's intensity changes
- **cta_presence**: Call-to-action or viewer directive (0-100)
  - "Try this", "Comment below", "Think about..."
  - Encourages interaction

**Calibration**: Scores above 65 indicate strong engagement potential.

#### 8.1.4 Content Density Score

**Definition**: Amount of valuable information per unit time.

**Formula**:
```
content_density_score = (
    0.40 * insights_per_minute +
    0.30 * fact_density +
    0.20 * actionability +
    0.10 * memorability
)
```

**Components**:
- **insights_per_minute**: Novel insights or learnings (0-100)
  - Count of Content Agent's "insight" moments
  - Normalized by clip duration
- **fact_density**: Facts, statistics, examples (0-100)
  - Count of "fact" moments from Content Agent
  - Higher for educational content
- **actionability**: Practical takeaways or advice (0-100)
  - Presence of "advice" or actionable steps
  - Important for tutorial/educational content
- **memorability**: Memorable quotes, analogies (0-100)
  - Identified by Content Agent as "memorable"
  - Includes metaphors, storytelling

**Calibration**: Educational content should score >70, entertainment >50.

#### 8.1.5 Trend Alignment Score

**Definition**: How well the clip aligns with current trends and platform culture.

**Formula**:
```
trend_alignment_score = (
    0.40 * keyword_match +
    0.30 * format_fit +
    0.20 * audience_match +
    0.10 * timing_relevance
)
```

**Components**:
- **keyword_match**: Trending keywords/topics present (0-100)
  - Requires external trend data (optional feature)
  - Can be configured per platform
- **format_fit**: Matches platform content style (0-100)
  - Instagram: high-energy, visual
  - YouTube: educational, in-depth
  - TikTok: quick, trendy
- **audience_match**: Appeals to target demographic (0-100)
  - Based on content type and tone
  - Configurable per use case
- **timing_relevance**: Timely or evergreen content (0-100)
  - News/events: time-sensitive
  - Tutorials/advice: evergreen

**Calibration**: Platform-dependent; TikTok requires >75, YouTube >60.

#### 8.1.6 Audio Quality Score

**Definition**: Technical audio quality within the clip.

**Formula**:
```
audio_quality_score = (
    0.40 * speech_clarity +
    0.30 * noise_level +
    0.20 * volume_consistency +
    0.10 * audio_completeness
)
```

**Components**:
- **speech_clarity**: Transcription confidence (0-100)
  - Average word confidence from Whisper API
  - >0.95 confidence → 100, <0.70 → 0
- **noise_level**: Background noise/interference (0-100)
  - Requires audio analysis (librosa or FFmpeg)
  - Low noise → 100, high noise → 0
- **volume_consistency**: Stable volume throughout (0-100)
  - No sudden loud/quiet moments
  - Analyzed via audio waveform
- **audio_completeness**: No audio dropouts (0-100)
  - Checks for silence gaps or cutoffs

**Calibration**: Minimum threshold of 60 required.

### 8.2 Composite Score Calculation

The final composite score is a weighted average of all metrics:

```python
def calculate_composite_score(clip, platform):
    weights = get_platform_weights(platform)
    
    composite = (
        weights['virality'] * clip.virality_score +
        weights['completeness'] * clip.completeness_score +
        weights['engagement'] * clip.engagement_score +
        weights['content_density'] * clip.content_density_score +
        weights['trend_alignment'] * clip.trend_alignment_score +
        weights['audio_quality'] * clip.audio_quality_score
    )
    
    return composite
```

**Default Weights**:
```json
{
  "instagram": {
    "virality": 0.25,
    "completeness": 0.15,
    "engagement": 0.25,
    "content_density": 0.15,
    "trend_alignment": 0.15,
    "audio_quality": 0.05
  },
  "youtube": {
    "virality": 0.15,
    "completeness": 0.25,
    "engagement": 0.20,
    "content_density": 0.25,
    "trend_alignment": 0.10,
    "audio_quality": 0.05
  },
  "tiktok": {
    "virality": 0.30,
    "completeness": 0.10,
    "engagement": 0.25,
    "content_density": 0.10,
    "trend_alignment": 0.20,
    "audio_quality": 0.05
  }
}
```

### 8.3 Score Visualization

Each clip's metadata includes a score breakdown:

```json
{
  "clip_id": "clip_001",
  "scores": {
    "virality_score": 82,
    "completeness_score": 75,
    "engagement_score": 88,
    "content_density_score": 70,
    "trend_alignment_score": 65,
    "audio_quality_score": 92,
    "composite_score": 78
  },
  "score_breakdown": {
    "virality": {
      "emotion_intensity": 85,
      "hook_strength": 90,
      "surprise_factor": 75,
      "controversy": 0
    },
    "engagement": {
      "hook_presence": 95,
      "pacing_score": 80,
      "question_usage": 90,
      "emotional_variance": 85,
      "cta_presence": 0
    }
  }
}
```

---

## 9. LLM-Powered NLP Pipeline

### 9.1 Pipeline Architecture

All NLP functionality is powered by carefully crafted LLM prompts rather than traditional NLP libraries. This provides:
- Superior semantic understanding
- Context-aware analysis
- Flexible and adaptable to different content types
- No need for training custom models

### 9.2 Prompt Engineering Principles

1. **Clear Role Definition**: Each prompt defines the agent's role and expertise
2. **Structured Output**: All prompts request JSON output for easy parsing
3. **Context Provision**: Full or relevant transcript context provided
4. **Example-Based**: Include examples in prompts for consistency
5. **Temperature Tuning**: Lower temperature (0.2-0.3) for analytical tasks, higher (0.6-0.8) for creative tasks
6. **Iterative Refinement**: Prompts can be updated without retraining

### 9.3 Master Prompt Templates

#### 9.3.1 System Prompt (All Agents)

```
You are an AI agent in a video clip generation system called Clipper. 
Your responses must be in valid JSON format only - no additional text.
Be precise with timestamps and scores.
Consider the platform context and audience when making recommendations.
```

#### 9.3.2 Content Analysis Prompt

```
Role: You are a Content Analysis Expert specializing in identifying valuable moments in video content.

Task: Analyze this transcript segment and identify moments of high information value.

Transcript:
{transcript_with_timestamps}

Identify moments that contain:
1. Key quotes or statements worth highlighting
2. Important facts, statistics, or data
3. Novel or surprising information
4. Actionable advice or insights
5. Memorable analogies or explanations

For each moment, provide:
- start_time: float (seconds)
- end_time: float (seconds)
- content_summary: string (1-2 sentences)
- importance_score: float (0-10)
- content_type: "quote" | "fact" | "insight" | "advice" | "analogy"
- reasoning: string (why this is valuable)

Output only valid JSON:
{
  "content_moments": [
    {
      "start_time": 45.2,
      "end_time": 58.7,
      "content_summary": "...",
      "importance_score": 8.5,
      "content_type": "insight",
      "reasoning": "..."
    }
  ]
}
```

#### 9.3.3 Emotion Detection Prompt

```
Role: You are an Emotion Analysis Expert specializing in detecting emotional moments in speech.

Task: Analyze this transcript for emotional peaks, valleys, and engaging moments.

Transcript:
{transcript_with_timestamps}

Identify moments with:
1. High emotional intensity (excitement, enthusiasm, passion)
2. Humor or laughter-inducing content
3. Dramatic or intense moments
4. Surprising emotional shifts
5. Relatable frustrations or struggles

For each moment, provide:
- start_time: float (seconds)
- end_time: float (seconds)
- emotion_type: "excitement" | "humor" | "intensity" | "surprise" | "frustration"
- intensity: float (0-10)
- virality_potential: float (0-10)
- expected_reaction: string (how audience will react)
- reasoning: string

Example emotions:
- excitement: "This changes everything!", high energy
- humor: jokes, funny anecdotes, playful banter
- intensity: serious warnings, dramatic revelations
- surprise: unexpected information, plot twists
- frustration: relatable complaints, common problems

Output only valid JSON:
{
  "emotional_moments": [
    {
      "start_time": 120.5,
      "end_time": 135.8,
      "emotion_type": "excitement",
      "intensity": 9.0,
      "virality_potential": 8.5,
      "expected_reaction": "viewers will feel motivated and inspired",
      "reasoning": "Speaker's energy peaks when describing the breakthrough"
    }
  ]
}
```

#### 9.3.4 Topic Segmentation Prompt

```
Role: You are a Topic Modeling Expert specializing in identifying coherent topic segments.

Task: Divide this transcript into coherent topic segments.

Full Transcript:
{full_transcript_with_timestamps}

Identify:
1. Major topic transitions (when subject changes significantly)
2. Sub-topics within main topics
3. Tangents and returns to main topic

For each segment, provide:
- start_time: float (seconds)
- end_time: float (seconds)
- topic_summary: string (1-2 sentences)
- coherence_score: float (0-10, how self-contained is this segment)
- is_self_contained: boolean (can be understood without prior context)
- subtopics: array of strings

Guidelines:
- Segments should be 30+ seconds for meaningful clips
- High coherence means one focused topic
- Self-contained segments make better clips

Output only valid JSON:
{
  "topic_segments": [
    {
      "start_time": 0.0,
      "end_time": 185.4,
      "topic_summary": "Introduction to machine learning concepts",
      "coherence_score": 8.5,
      "is_self_contained": true,
      "subtopics": ["definition", "basic concepts", "applications"]
    }
  ]
}
```

#### 9.3.5 Engagement Hook Prompt

```
Role: You are a Social Media Engagement Expert specializing in identifying viral moments.

Task: Find engagement hooks that would capture attention on social media.

Transcript:
{transcript_with_timestamps}

Platform Context: {platform} (Instagram Reels / YouTube Shorts / TikTok)

Identify:
1. Questions (rhetorical or direct to audience)
2. Cliffhangers or unresolved tension
3. Controversial or polarizing statements
4. Pattern interrupts (unexpected turns)
5. Challenges or calls-to-action
6. Relatable problems or frustrations

For each hook, provide:
- timestamp: float (seconds, when hook occurs)
- hook_type: "question" | "cliffhanger" | "controversy" | "pattern_interrupt" | "cta" | "relatable"
- engagement_potential: float (0-10)
- expected_behavior: "comment" | "share" | "save" | "stitch" | "duet"
- hook_text: string (the actual hook from transcript)
- reasoning: string

Engagement Hook Examples:
- question: "Have you ever wondered why...?"
- cliffhanger: "But what happened next will surprise you..."
- controversy: "Most people get this completely wrong..."
- pattern_interrupt: "Stop! Before you do that..."
- cta: "Try this one simple trick..."
- relatable: "We've all been there..."

Output only valid JSON:
{
  "engagement_hooks": [
    {
      "timestamp": 34.2,
      "hook_type": "question",
      "engagement_potential": 8.5,
      "expected_behavior": "comment",
      "hook_text": "Have you ever wondered why your code runs perfectly on your machine but fails in production?",
      "reasoning": "Highly relatable question that will spark discussion"
    }
  ]
}
```

#### 9.3.6 Clip Proposal Prompt

```
Role: You are a Clip Generation Expert specializing in creating viral short-form content.

Task: Propose specific clips based on the analysis data provided.

Context:
- Platform: {platform}
- Video Duration: {total_duration} seconds
- Target Clip Duration: {min_duration}-{max_duration} seconds
- Desired Number of Clips: {clip_count}

Analysis Data:
{aggregated_analysis_json}

Instructions:
1. Propose {clip_count * 2} clip candidates (we'll validate and select the best)
2. Each clip must:
   - Be {min_duration}-{max_duration} seconds long
   - Start and end at natural sentence/thought boundaries
   - Be contextually complete (understandable standalone)
   - Have at least one engagement hook
   - Not overlap with other proposals by more than 25%

3. Prioritize clips that:
   - Have high emotional peaks or engagement hooks
   - Contain valuable insights or surprising facts
   - Match the platform's content style
   - Can generate comments, shares, or saves

For each clip proposal, provide:
- clip_id: string (unique identifier)
- start_time: float (seconds)
- end_time: float (seconds)
- duration: float (calculated)
- title: string (compelling title for the clip)
- description: string (why this clip will perform well)
- target_audience: string (who will love this)
- primary_hook: string (what grabs attention)
- key_moments: array of timestamps with notable moments
- platform_fit_reasoning: string (why this works for {platform})

Think about:
- Does this clip have a strong opening (first 2-3 seconds)?
- Does it deliver value or entertainment?
- Will viewers watch it multiple times?
- Does it encourage engagement (comment/share)?

Output only valid JSON (sorted by predicted performance, best first):
{
  "clip_proposals": [
    {
      "clip_id": "proposal_001",
      "start_time": 125.5,
      "end_time": 158.3,
      "duration": 32.8,
      "title": "The Surprising Truth About...",
      "description": "High-energy segment with emotional peak and surprising revelation",
      "target_audience": "Developers who struggle with debugging",
      "primary_hook": "Controversial statement about common misconception",
      "key_moments": [
        {"time": 125.5, "note": "Opens with bold question"},
        {"time": 145.2, "note": "Emotional peak - excitement"},
        {"time": 155.0, "note": "Surprising fact revealed"}
      ],
      "platform_fit_reasoning": "Fast-paced, controversial opening perfect for TikTok's algorithm"
    }
  ]
}
```

#### 9.3.7 Quality Assurance Prompt

```
Role: You are a Quality Assurance Expert for social media content.

Task: Validate these clip proposals against quality criteria.

Clip Proposals:
{clip_proposals_json}

Full Transcript (for context):
{full_transcript_with_timestamps}

Platform: {platform}
Platform Requirements:
- Duration: {min_duration}-{max_duration} seconds
- Aspect Ratio: 9:16
- Captions: {required/optional}

For each clip proposal, verify:

1. COMPLETENESS (0-100):
   - Starts at sentence/thought boundary (not mid-sentence)?
   - Ends at sentence/thought boundary?
   - No dangling references to previous context?
   - Delivers complete idea or story?

2. CONTEXT INDEPENDENCE (0-100):
   - Can be understood without watching previous content?
   - All references are explained within clip?
   - No missing setup or context?

3. ENGAGEMENT (0-100):
   - Has strong hook in first 3 seconds?
   - Maintains interest throughout?
   - Has clear payoff or value?
   - Encourages viewer action (comment/share)?

4. TECHNICAL COMPLIANCE (0-100):
   - Duration within platform limits?
   - Clean audio (no cuts mid-word)?
   - Appropriate content (no policy violations)?

5. OVERALL QUALITY (0-100):
   - Would you share this clip?
   - Does it represent the video well?
   - Is it worth the viewer's time?

For each clip, provide:
- clip_id: string (matching proposal)
- completeness_score: float (0-100)
- context_independence_score: float (0-100)
- engagement_score: float (0-100)
- technical_compliance_score: float (0-100)
- overall_quality_score: float (0-100)
- approved: boolean (true if overall >= 70)
- issues: array of strings (problems found)
- suggestions: array of strings (improvements)
- recommendation: "approve" | "revise" | "reject"

Output only valid JSON:
{
  "validation_results": [
    {
      "clip_id": "proposal_001",
      "completeness_score": 85,
      "context_independence_score": 90,
      "engagement_score": 88,
      "technical_compliance_score": 100,
      "overall_quality_score": 89,
      "approved": true,
      "issues": [],
      "suggestions": ["Consider trimming 2s from end for tighter pacing"],
      "recommendation": "approve"
    }
  ]
}
```

### 9.4 Prompt Optimization Strategies

#### 9.4.1 Few-Shot Learning
Include 1-2 examples in prompts to guide output format:

```
Example 1:
Input: "So the interesting thing is, machine learning isn't actually that complicated..."
Output: {
  "emotion_type": "enthusiasm",
  "intensity": 7.5,
  "reasoning": "Speaker uses reassuring tone to demystify complex topic"
}

Example 2:
Input: "This is absolutely mind-blowing! When I discovered this..."
Output: {
  "emotion_type": "excitement",
  "intensity": 9.5,
  "reasoning": "High-energy language and personal discovery creates strong emotional peak"
}

Now analyze: {actual_transcript}
```

#### 9.4.2 Chain-of-Thought Prompting
For complex analysis, ask LLM to show reasoning:

```
Before providing the final JSON output, think step-by-step:
1. What is the main topic of this segment?
2. What emotions are expressed?
3. Are there any engagement hooks?
4. Is this segment self-contained?
5. What score does it deserve and why?

Then provide your JSON output.
```

#### 9.4.3 Constrained Generation
Use strict schema definitions:

```python
from pydantic import BaseModel, Field

class EmotionalMoment(BaseModel):
    start_time: float = Field(..., ge=0)
    end_time: float = Field(..., ge=0)
    emotion_type: Literal["excitement", "humor", "intensity", "surprise", "frustration"]
    intensity: float = Field(..., ge=0, le=10)
    virality_potential: float = Field(..., ge=0, le=10)
    reasoning: str = Field(..., min_length=10)

# Use OpenAI function calling to enforce schema
response = openai.ChatCompletion.create(
    model="gpt-4-turbo",
    messages=[...],
    functions=[{
        "name": "detect_emotions",
        "description": "Detect emotional moments",
        "parameters": EmotionalMoment.schema()
    }],
    function_call={"name": "detect_emotions"}
)
```

#### 9.4.4 Caching Strategy

Cache LLM responses to reduce API costs and latency:

```python
import hashlib
import json

def get_cache_key(prompt, model, temperature):
    content = f"{prompt}_{model}_{temperature}"
    return hashlib.sha256(content.encode()).hexdigest()

def call_llm_with_cache(prompt, model, temperature):
    cache_key = get_cache_key(prompt, model, temperature)
    
    # Check cache
    if cached_response := cache.get(cache_key):
        return json.loads(cached_response)
    
    # Call LLM
    response = openai.ChatCompletion.create(...)
    
    # Cache response
    cache.set(cache_key, json.dumps(response), ttl=86400)  # 24 hours
    
    return response
```

### 9.5 Error Handling & Retries

```python
import backoff
import google.generativeai as genai
from google.api_core import exceptions as google_exceptions

@backoff.on_exception(
    backoff.expo,
    (google_exceptions.ResourceExhausted, google_exceptions.DeadlineExceeded),
    max_tries=3,
    max_time=60
)
def call_llm_agent(prompt, agent_config):
    try:
        # Configure Gemini
        model = genai.GenerativeModel(
            model_name=agent_config.model,
            generation_config={
                "temperature": agent_config.temperature,
                "max_output_tokens": agent_config.max_tokens,
            }
        )
        
        # Combine system prompt and user prompt
        full_prompt = f"{agent_config.system_prompt}\n\n{prompt}"
        
        response = model.generate_content(full_prompt)
        
        # Parse JSON response
        result = json.loads(response.text)
        validate_schema(result, agent_config.schema)
        
        return result
        
    except json.JSONDecodeError:
        # Retry with stricter prompt
        return retry_with_json_enforcement(prompt, agent_config)
    except ValidationError as e:
        # Log validation error and return default
        logger.error(f"Schema validation failed: {e}")
        return get_default_response(agent_config.agent_type)
    except google_exceptions.ResourceExhausted:
        logger.warning("Gemini API rate limit hit, backing off...")
        raise
```

### 9.6 Parallel Processing

Process multiple agents in parallel to reduce latency:

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor
import google.generativeai as genai

async def analyze_transcript_parallel(transcript):
    with ThreadPoolExecutor(max_workers=4) as executor:
        loop = asyncio.get_event_loop()
        
        tasks = [
            loop.run_in_executor(executor, content_agent.analyze, transcript),
            loop.run_in_executor(executor, emotion_agent.analyze, transcript),
            loop.run_in_executor(executor, topic_agent.analyze, transcript),
            loop.run_in_executor(executor, engagement_agent.analyze, transcript)
        ]
        
        results = await asyncio.gather(*tasks)
        
        return {
            "content_moments": results[0],
            "emotional_moments": results[1],
            "topic_segments": results[2],
            "engagement_hooks": results[3]
        }
```

---

## 10. CLI Interface Design

### 10.1 Command Structure

```bash
clipper [COMMAND] [OPTIONS]
```

### 10.2 Available Commands

#### 10.2.1 Generate Command

Primary command to generate clips from a video.

```bash
clipper generate <video_file> [OPTIONS]
```

**Arguments**:
- `video_file`: Path to input video file (required)

**Options**:
```
--platform, -p          Target platform (instagram|youtube|tiktok) [default: instagram]
--count, -n             Number of clips to generate [default: 5]
--min-duration         Minimum clip duration in seconds [default: 15]
--max-duration         Maximum clip duration in seconds [default: 60]
--output-dir, -o       Output directory path [default: ./output]
--quality-threshold    Minimum quality score (0-100) [default: 70]
--config, -c           Path to custom config file
--no-captions          Disable auto-generated captions
--no-format            Skip platform-specific formatting
--cache-transcript     Save transcript for reuse [default: true]
--verbose, -v          Verbose output
--help, -h             Show help message
```

**Examples**:
```bash
# Basic usage
clipper generate podcast.mp4

# Generate 10 clips for TikTok
clipper generate podcast.mp4 --platform tiktok --count 10

# Custom duration range
clipper generate interview.mp4 --min-duration 20 --max-duration 45

# Use custom configuration
clipper generate lecture.mp4 --config my_config.yaml

# Verbose output for debugging
clipper generate video.mp4 --verbose
```

**Output**:
```
🎬 Clipper - AI-Powered Video Clip Generator

📁 Input: podcast.mp4 (1:24:35)
🎯 Platform: Instagram Reels
📊 Target: 5 clips (15-60s each)

⚙️  Processing Pipeline:
  [1/6] Extracting audio... ✓ (3.2s)
  [2/6] Transcribing (Whisper API)... ✓ (42.5s)
  [3/6] Analyzing content (4 agents)... ✓ (18.3s)
  [4/6] Generating clip proposals... ✓ (12.1s)
  [5/6] Cutting and formatting... ✓ (25.4s)
  [6/6] Generating captions... ✓ (8.7s)

✨ Generated 5 clips:

  📹 clip_001.mp4 (32s) - Score: 89/100
     "The Surprising Truth About Productivity"
     💡 High virality potential, strong emotional peak

  📹 clip_002.mp4 (28s) - Score: 85/100
     "Why Most People Get This Wrong"
     🎯 Controversial hook, high engagement

  📹 clip_003.mp4 (45s) - Score: 82/100
     "The One Thing That Changed Everything"
     📚 Dense content, actionable insight

  📹 clip_004.mp4 (24s) - Score: 78/100
     "A Common Mistake You're Probably Making"
     🤔 Relatable problem, good pacing

  📹 clip_005.mp4 (38s) - Score: 76/100
     "The Unexpected Benefit Nobody Talks About"
     ✨ Surprise factor, novel information

📂 Output saved to: ./output/podcast_20240507_143022/
   ├── clips/ (5 MP4 files)
   ├── captions/ (5 SRT files)
   └── metadata.json

⏱️  Total time: 1m 50s
💰 API cost: ~$0.85
```

#### 10.2.2 Configure Command

Set up default configuration.

```bash
clipper configure [OPTIONS]
```

**Options**:
```
--set-api-key          Set OpenAI API key
--set-platform        Set default platform
--set-output-dir      Set default output directory
--show                Show current configuration
--edit                Open config file in editor
```

**Examples**:
```bash
# Set API key
clipper configure --set-api-key sk-...

# View current config
clipper configure --show

# Edit config file
clipper configure --edit
```

#### 10.2.3 Batch Command

Process multiple videos in batch.

```bash
clipper batch <input_directory> [OPTIONS]
```

**Arguments**:
- `input_directory`: Directory containing video files

**Options**:
```
--pattern            File pattern to match [default: "*.mp4"]
--platform          Target platform (same for all videos)
--count             Number of clips per video [default: 5]
--parallel          Number of videos to process in parallel [default: 1]
--output-dir        Output directory [default: ./output/batch]
--continue-on-error Continue if a video fails [default: true]
```

**Examples**:
```bash
# Process all MP4 files in directory
clipper batch ./videos/

# Process with custom pattern
clipper batch ./videos/ --pattern "interview_*.mp4"

# Process 3 videos in parallel
clipper batch ./videos/ --parallel 3
```

#### 10.2.4 Export Command

Export clips from a previous job.

```bash
clipper export <job_id> [OPTIONS]
```

**Arguments**:
- `job_id`: Job ID from previous run

**Options**:
```
--platform          Re-export for different platform
--clips             Specific clip IDs to export (comma-separated)
--output-dir        Output directory
```

**Examples**:
```bash
# Export existing job for different platform
clipper export job_abc123 --platform tiktok

# Export specific clips only
clipper export job_abc123 --clips clip_001,clip_003
```

#### 10.2.5 Info Command

Show information about a processed video.

```bash
clipper info <video_file_or_job_id>
```

**Output**:
```
📊 Video Information

Video: podcast.mp4
Duration: 1:24:35
Processed: 2024-05-07 14:30:22
Job ID: job_abc123

Transcript:
  - Word count: 12,450
  - Language: English
  - Confidence: 96.3%

Analysis:
  - Content moments: 24
  - Emotional peaks: 8
  - Topic segments: 15
  - Engagement hooks: 12

Clips Generated: 5
  - Average score: 82/100
  - Total duration: 2m 47s

Output: ./output/podcast_20240507_143022/
```

#### 10.2.6 Version Command

Show version and system information.

```bash
clipper version [--verbose]
```

### 10.3 Configuration File

**Location**: `~/.clipper/config.yaml` or `./clipper.yaml`

```yaml
# Clipper Configuration File

# API Configuration
api:
  gemini_api_key: ${GEMINI_API_KEY}  # Can use env var
  whisper_model: base  # Options: tiny, base, small, medium, large-v2, large-v3
  whisper_device: cpu  # Options: cpu, cuda (for NVIDIA GPU)
  gemini_model: gemini-1.5-pro  # or gemini-1.5-flash for faster/cheaper
  max_retries: 3
  timeout: 60

# Default Settings
defaults:
  platform: instagram
  clip_count: 5
  min_duration: 15
  max_duration: 60
  quality_threshold: 70
  output_dir: ./output

# Platform Presets
platforms:
  instagram:
    aspect_ratio: "9:16"
    max_duration: 90
    captions_required: true
    caption_style:
      font: "Arial Bold"
      font_size: 48
      color: "white"
      outline_color: "black"
      outline_width: 2
      position: "center"
    metric_weights:
      virality: 0.25
      completeness: 0.15
      engagement: 0.25
      content_density: 0.15
      trend_alignment: 0.15
      audio_quality: 0.05

  youtube:
    aspect_ratio: "9:16"
    max_duration: 60
    captions_required: false
    metric_weights:
      virality: 0.15
      completeness: 0.25
      engagement: 0.20
      content_density: 0.25
      trend_alignment: 0.10
      audio_quality: 0.05

  tiktok:
    aspect_ratio: "9:16"
    max_duration: 60
    captions_required: true
    caption_style:
      font: "Arial Bold"
      font_size: 52
      color: "white"
      outline_color: "black"
      outline_width: 3
      position: "center"
    metric_weights:
      virality: 0.30
      completeness: 0.10
      engagement: 0.25
      content_density: 0.10
      trend_alignment: 0.20
      audio_quality: 0.05

# Agent Configuration
agents:
  orchestrator:
    model: gemini-1.5-pro
    temperature: 0.3
    max_tokens: 4000
  
  analysis:
    model: gemini-1.5-pro  # Can use gemini-1.5-flash for faster processing
    temperature: 0.5
    max_tokens: 2000
  
  proposal:
    model: gemini-1.5-pro
    temperature: 0.7
    max_tokens: 3000
  
  qa:
    model: gemini-1.5-pro
    temperature: 0.2
    max_tokens: 2000

# Processing Options
processing:
  cache_transcripts: true
  cache_dir: ~/.clipper/cache
  parallel_agents: true
  audio_extraction:
    sample_rate: 16000
    channels: 1
  video_cutting:
    padding_seconds: 0.5
    re_encode: false
  caption_generation:
    max_line_length: 40
    max_lines: 2
    words_per_caption: 3

# Output Options
output:
  video_codec: libx264
  video_bitrate: 5000k
  audio_codec: aac
  audio_bitrate: 192k
  metadata_format: json
  include_srt: true
  organize_by_date: true

# Logging
logging:
  level: INFO
  file: ~/.clipper/logs/clipper.log
  console: true
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

### 10.4 Environment Variables

```bash
# Required
OPENAI_API_KEY=sk-...

# Optional
CLIPPER_CONFIG_PATH=~/my_config.yaml
CLIPPER_OUTPUT_DIR=~/Videos/clips
CLIPPER_CACHE_DIR=~/cache
CLIPPER_LOG_LEVEL=DEBUG
```

### 10.5 Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | General error |
| 2 | Invalid input (file not found, unsupported format) |
| 3 | API error (authentication, rate limit) |
| 4 | Processing error (transcription failed, analysis failed) |
| 5 | Configuration error (invalid config, missing API key) |

---

## 11. Platform-Specific Formatting

### 11.1 Platform Requirements Matrix

| Feature | Instagram Reels | YouTube Shorts | TikTok |
|---------|----------------|----------------|--------|
| **Aspect Ratio** | 9:16 (1080x1920) | 9:16 (1080x1920) | 9:16 (1080x1920) |
| **Min Duration** | 15s | 15s | 15s |
| **Max Duration** | 90s | 60s | 60s |
| **Max File Size** | 4GB | 256MB | 287.6MB |
| **Video Codec** | H.264 | H.264 | H.264 |
| **Frame Rate** | 30-60 FPS | 24-60 FPS | 30-60 FPS |
| **Audio Codec** | AAC | AAC | AAC |
| **Captions** | Highly recommended | Optional | Highly recommended |
| **Cover Frame** | First frame important | First frame important | First frame critical |

### 11.2 Format Adapter Implementation

#### 11.2.1 Aspect Ratio Conversion

For landscape (16:9) to portrait (9:16) conversion:

**Strategy 1: Smart Crop (Center-Weighted)**
```python
def smart_crop_to_portrait(input_video, output_video):
    """
    Intelligently crop landscape video to portrait format.
    
    Approaches:
    1. Detect faces and keep them centered
    2. Follow movement (track speaker)
    3. Center crop as fallback
    """
    # Get video dimensions
    width, height = get_video_dimensions(input_video)
    
    # Calculate target dimensions (9:16)
    target_width = int(height * 9 / 16)
    
    if target_width <= width:
        # Video is wide enough, crop horizontally
        crop_x = (width - target_width) // 2
        
        # Use face detection to adjust crop
        faces = detect_faces_in_video(input_video)
        if faces:
            avg_face_center = calculate_average_face_center(faces)
            crop_x = max(0, min(width - target_width, avg_face_center - target_width // 2))
        
        ffmpeg_crop_filter = f"crop={target_width}:{height}:{crop_x}:0"
    else:
        # Video is too tall, add letterboxing or scale
        # (Rare for landscape videos)
        target_height = int(width * 16 / 9)
        ffmpeg_crop_filter = f"scale={width}:{target_height},pad={width}:{height}:0:(oh-ih)/2"
    
    # Apply crop
    ffmpeg.input(input_video) \
          .filter('crop', target_width, height, crop_x, 0) \
          .filter('scale', 1080, 1920) \
          .output(output_video, vcodec='libx264', acodec='aac') \
          .run()
```

**Strategy 2: Zoom and Track**
```python
def zoom_and_track(input_video, output_video):
    """
    Zoom into the action and track speaker/subject.
    Works well for talking-head videos.
    """
    # Detect and track primary subject
    subject_positions = track_subject_over_time(input_video)
    
    # Generate dynamic crop filter
    crop_filter = generate_dynamic_crop_filter(subject_positions, target_aspect=9/16)
    
    # Apply with zoompan filter
    ffmpeg.input(input_video) \
          .filter('zoompan', z='1.5', d=1, x=crop_filter['x'], y=crop_filter['y']) \
          .filter('scale', 1080, 1920) \
          .output(output_video) \
          .run()
```

#### 11.2.2 Caption Generation and Overlay

```python
def generate_and_burn_captions(video_file, transcript, output_file, style):
    """
    Generate captions from transcript and burn into video.
    
    Args:
        video_file: Input video path
        transcript: Timestamped transcript
        output_file: Output video path
        style: Caption style configuration
    """
    # Generate SRT file
    srt_file = generate_srt(transcript, max_line_length=style.max_line_length)
    
    # Create subtitles filter with styling
    subtitle_filter = (
        f"subtitles={srt_file}:force_style='"
        f"FontName={style.font},"
        f"FontSize={style.font_size},"
        f"PrimaryColour=&H{color_to_hex(style.color)},"
        f"OutlineColour=&H{color_to_hex(style.outline_color)},"
        f"Outline={style.outline_width},"
        f"Alignment={get_alignment_code(style.position)},"
        f"MarginV=80"  # Margin from bottom
        f"'"
    )
    
    # Apply captions
    ffmpeg.input(video_file) \
          .filter('subtitles', srt_file, force_style=style.to_ass_style()) \
          .output(output_file) \
          .run()

def generate_srt(transcript, max_line_length=40):
    """
    Generate SRT file from timestamped transcript.
    
    Features:
    - Smart line breaking (3-5 words per caption)
    - Maintains readability
    - Synced with speech timing
    """
    srt_entries = []
    entry_id = 1
    
    # Group words into caption chunks
    chunks = create_caption_chunks(transcript.words, words_per_chunk=3)
    
    for chunk in chunks:
        start_time = chunk[0].start_time
        end_time = chunk[-1].end_time
        text = " ".join(word.text for word in chunk)
        
        # Format as SRT entry
        srt_entries.append(f"{entry_id}\n"
                          f"{format_srt_time(start_time)} --> {format_srt_time(end_time)}\n"
                          f"{text}\n")
        entry_id += 1
    
    # Write to file
    srt_file = "captions.srt"
    with open(srt_file, 'w', encoding='utf-8') as f:
        f.write("\n".join(srt_entries))
    
    return srt_file
```

#### 11.2.3 Platform-Specific Optimizations

**Instagram Reels**:
```python
def optimize_for_instagram(clip_file):
    """
    Optimize clip for Instagram Reels:
    - High contrast (better visibility)
    - Loud and clear audio
    - Strong opening frame
    - Captions with bold styling
    """
    return {
        'video_filters': [
            'eq=contrast=1.1:brightness=0.05',  # Increase contrast
            'unsharp=5:5:0.8:3:3:0.4',  # Sharpen slightly
        ],
        'audio_filters': [
            'loudnorm=I=-16:TP=-1.5:LRA=11',  # Normalize loudness
            'highpass=f=200',  # Remove low rumble
        ],
        'caption_style': {
            'font_size': 48,
            'font': 'Arial Bold',
            'color': 'white',
            'outline_width': 3,
            'position': 'bottom_center'
        },
        'cover_frame': 'optimize'  # Enhance first frame
    }
```

**YouTube Shorts**:
```python
def optimize_for_youtube(clip_file):
    """
    Optimize for YouTube Shorts:
    - Educational/clear presentation
    - Good audio quality
    - Optional captions
    - YouTube-friendly metadata
    """
    return {
        'video_filters': [
            'eq=contrast=1.05',  # Slight contrast boost
        ],
        'audio_filters': [
            'loudnorm=I=-14:TP=-1:LRA=11',  # YouTube loudness standard
        ],
        'caption_style': {
            'font_size': 42,
            'font': 'Roboto',
            'color': 'white',
            'outline_width': 2,
            'position': 'bottom_center'
        },
        'metadata': {
            'title': 'Generated via Clipper',
            'description': 'Auto-generated clip from long-form content'
        }
    }
```

**TikTok**:
```python
def optimize_for_tiktok(clip_file):
    """
    Optimize for TikTok:
    - Maximum engagement (bright, energetic)
    - Strong captions (critical for TikTok)
    - Loud audio
    - Attention-grabbing first frame
    """
    return {
        'video_filters': [
            'eq=contrast=1.15:brightness=0.08:saturation=1.1',  # Boost all
            'unsharp=5:5:1.0:3:3:0.5',  # Extra sharpness
        ],
        'audio_filters': [
            'loudnorm=I=-14:TP=-1:LRA=7',  # Loud normalization
            'highpass=f=200',
            'bass=g=3',  # Slight bass boost
        ],
        'caption_style': {
            'font_size': 52,
            'font': 'Arial Black',
            'color': 'white',
            'outline_width': 3,
            'position': 'center',
            'animation': 'word_pop'  # Trendy word-by-word animation
        },
        'cover_frame': 'maximize_attention'
    }
```

### 11.3 Format Adapter Pipeline

```mermaid
flowchart LR
    RawClip[Raw Clip] --> AspectRatio[Aspect Ratio<br/>Conversion]
    AspectRatio --> Optimization[Platform<br/>Optimization]
    Optimization --> Captions[Caption<br/>Generation]
    Captions --> Encoding[Final<br/>Encoding]
    Encoding --> Output[Platform-Ready<br/>Clip]
    
    PlatformConfig[Platform Config] --> AspectRatio
    PlatformConfig --> Optimization
    PlatformConfig --> Captions
    PlatformConfig --> Encoding
```

---

## 12. File Structure & Outputs

### 12.1 Input Requirements

#### 12.1.1 Supported Video Formats
- **MP4** (recommended): H.264 video, AAC audio
- **MOV**: QuickTime format
- **AVI**: Audio Video Interleave
- **MKV**: Matroska container
- **WEBM**: Web-optimized format

#### 12.1.2 Input Constraints
- **Minimum Duration**: 5 minutes (to generate meaningful clips)
- **Maximum Duration**: 4 hours (API cost and processing time considerations)
- **Maximum File Size**: 5GB
- **Audio Requirements**: Must have audible speech (silence/music-only videos not supported)
- **Language**: English primary (expandable to other languages)
- **Resolution**: Minimum 480p, recommended 720p+

### 12.2 Output Structure

#### 12.2.1 Directory Structure

```
output/
└── {video_name}_{timestamp}/
    ├── clips/
    │   ├── clip_001_instagram.mp4
    │   ├── clip_002_instagram.mp4
    │   ├── clip_003_instagram.mp4
    │   ├── clip_004_instagram.mp4
    │   └── clip_005_instagram.mp4
    ├── captions/
    │   ├── clip_001.srt
    │   ├── clip_002.srt
    │   ├── clip_003.srt
    │   ├── clip_004.srt
    │   └── clip_005.srt
    ├── metadata.json
    ├── transcript.json
    ├── analysis.json
    └── report.html (optional)
```

#### 12.2.2 Output Files

**Clip Files (`clips/*.mp4`)**:
- Format: MP4 container
- Video Codec: H.264 (libx264)
- Audio Codec: AAC
- Resolution: 1080x1920 (9:16)
- Frame Rate: 30 FPS (maintains source FPS if higher)
- Bitrate: 5000 Kbps video, 192 Kbps audio
- Naming: `clip_{id}_{platform}.mp4`

**Caption Files (`captions/*.srt`)**:
- Format: SubRip (.srt)
- Encoding: UTF-8
- Word-level or phrase-level timing
- Can be used with or separate from burned-in captions

**Metadata File (`metadata.json`)**:
```json
{
  "job_id": "job_abc123",
  "video_source": "podcast_episode_42.mp4",
  "processing_date": "2024-05-07T14:30:22Z",
  "platform": "instagram",
  "config": {
    "clip_count": 5,
    "min_duration": 15,
    "max_duration": 60,
    "quality_threshold": 70
  },
  "transcript": {
    "duration": 5075.3,
    "word_count": 12450,
    "language": "en",
    "confidence": 0.963
  },
  "analysis_summary": {
    "content_moments": 24,
    "emotional_peaks": 8,
    "topic_segments": 15,
    "engagement_hooks": 12
  },
  "clips": [
    {
      "clip_id": "clip_001",
      "file_name": "clip_001_instagram.mp4",
      "start_time": 245.5,
      "end_time": 277.8,
      "duration": 32.3,
      "title": "The Surprising Truth About Productivity",
      "description": "High-energy segment discussing common productivity misconceptions",
      "transcript_excerpt": "So here's the thing that nobody tells you about productivity...",
      "scores": {
        "virality_score": 89,
        "completeness_score": 85,
        "engagement_score": 92,
        "content_density_score": 78,
        "trend_alignment_score": 72,
        "audio_quality_score": 95,
        "composite_score": 86
      },
      "key_moments": [
        {"time": 245.5, "type": "hook", "description": "Opens with controversial question"},
        {"time": 260.2, "type": "emotion_peak", "description": "Speaker excitement peaks"},
        {"time": 275.0, "type": "insight", "description": "Key insight delivered"}
      ],
      "suggested_metadata": {
        "title": "The Productivity Myth You Need to Know",
        "hashtags": ["#productivity", "#lifehacks", "#motivation", "#mindset"],
        "caption": "Most people get productivity completely wrong. Here's the truth... 👇",
        "posting_time": "morning" 
      }
    }
  ],
  "processing_stats": {
    "total_time_seconds": 110.5,
    "api_calls": {
      "whisper": 1,
      "gpt4": 8
    },
    "estimated_cost_usd": 0.85
  }
}
```

**Transcript File (`transcript.json`)**:
```json
{
  "video_id": "job_abc123",
  "duration": 5075.3,
  "language": "en",
  "segments": [
    {
      "id": 0,
      "start": 0.0,
      "end": 8.4,
      "text": "Welcome back to the podcast. Today we're talking about productivity.",
      "words": [
        {"word": "Welcome", "start": 0.0, "end": 0.5, "confidence": 0.99},
        {"word": "back", "start": 0.5, "end": 0.8, "confidence": 0.98},
        {"word": "to", "start": 0.8, "end": 0.9, "confidence": 0.99},
        {"word": "the", "start": 0.9, "end": 1.0, "confidence": 0.99},
        {"word": "podcast", "start": 1.0, "end": 1.6, "confidence": 0.99}
      ]
    }
  ]
}
```

**Analysis File (`analysis.json`)**:
```json
{
  "content_moments": [...],
  "emotional_moments": [...],
  "topic_segments": [...],
  "engagement_hooks": [...],
  "clip_proposals": [...]
}
```

**Report File (`report.html`)** (Optional):
- Visual HTML report with:
  - Video overview
  - Clip previews
  - Score visualizations
  - Analysis insights
  - Sharing recommendations

### 12.3 Cache Structure

```
cache/
├── transcripts/
│   └── {video_hash}.json
├── audio/
│   └── {video_hash}.wav
└── analysis/
    └── {video_hash}_analysis.json
```

Caching strategy:
- **Transcripts**: Cached indefinitely (expensive API call)
- **Audio**: Cached for 24 hours (large files)
- **Analysis**: Cached for 7 days (can be regenerated with different params)

---

## 13. Performance Considerations

### 13.1 Processing Time Estimates

For a 1-hour video:

#### CPU-Only Processing (Typical Laptop)
| Stage | Time | Percentage | Parallelizable |
|-------|------|------------|----------------|
| Audio Extraction | 5-10s | 2% | No |
| Transcription (Local Whisper-base) | 60-120s | 35% | No |
| Content Analysis (Gemini) | 15-25s | 5% | Yes (4 agents) |
| Clip Proposal (Gemini) | 10-15s | 3% | No |
| Quality Validation (Gemini) | 8-12s | 2% | No |
| Video Cutting | 40-60s | 12% | Yes (per clip) |
| Format Conversion | 30-50s | 10% | Yes (per clip) |
| Caption Generation | 10-15s | 3% | Yes (per clip) |
| **Total (CPU)** | **3-5 minutes** | **100%** | - |

#### GPU-Accelerated Processing (NVIDIA GPU with CUDA)
| Stage | Time | Percentage |
|-------|------|------------|
| Audio Extraction | 5-10s | 3% |
| Transcription (GPU Whisper-base) | 15-30s | 12% |
| Content Analysis (Gemini) | 15-25s | 10% |
| Clip Proposal (Gemini) | 10-15s | 7% |
| Quality Validation (Gemini) | 8-12s | 5% |
| Video Cutting | 40-60s | 25% |
| Format Conversion | 30-50s | 20% |
| Caption Generation | 10-15s | 8% |
| **Total (GPU)** | **2-3 minutes** | **100%** |

**Bottlenecks**:
1. **Transcription (CPU)**: Largest bottleneck without GPU (60-120s for 1hr video)
2. **Transcription (GPU)**: 4-5x faster with NVIDIA CUDA GPU (15-30s)
3. **Video Encoding**: CPU-intensive, can benefit from hardware encoding
4. **Gemini API Calls**: Minimal latency, very fast responses

**Performance Tips**:
- Use GPU for 4-5x faster transcription
- Use smaller Whisper model (tiny/base) for 2-3x speedup with minor quality trade-off
- Use Gemini-1.5-Flash instead of Pro for faster analysis
- Enable parallel clip processing

### 13.2 Optimization Strategies

#### 13.2.1 Parallel Processing

```python
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import asyncio

# Parallel agent analysis
async def parallel_analysis(transcript):
    agents = [content_agent, emotion_agent, topic_agent, engagement_agent]
    
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(agent.analyze(transcript)) for agent in agents]
    
    return [task.result() for task in tasks]

# Parallel clip processing
def parallel_clip_generation(clips, video_file):
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
        futures = [
            executor.submit(process_clip, clip, video_file)
            for clip in clips
        ]
        return [f.result() for f in futures]
```

#### 13.2.2 Caching Strategy

```python
class TranscriptCache:
    def __init__(self, cache_dir):
        self.cache_dir = cache_dir
    
    def get_cache_key(self, video_file):
        # Hash file content (first 1MB + last 1MB + size)
        return hashlib.sha256(
            self._read_chunks(video_file) + str(os.path.getsize(video_file))
        ).hexdigest()
    
    def get(self, video_file):
        cache_key = self.get_cache_key(video_file)
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        if os.path.exists(cache_file):
            with open(cache_file, 'r') as f:
                return json.load(f)
        return None
    
    def set(self, video_file, transcript):
        cache_key = self.get_cache_key(video_file)
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        with open(cache_file, 'w') as f:
            json.dump(transcript, f)
```

#### 13.2.3 Progressive Output

```python
class ProgressiveProcessor:
    def __init__(self, callback):
        self.callback = callback
    
    def process_with_progress(self, video_file):
        # Stage 1: Extract audio
        self.callback(stage="audio_extraction", progress=0.1)
        audio_file = extract_audio(video_file)
        
        # Stage 2: Transcribe
        self.callback(stage="transcription", progress=0.2)
        transcript = transcribe(audio_file)
        
        # Stage 3: Analysis
        self.callback(stage="analysis", progress=0.4)
        analysis = analyze(transcript)
        
        # Stage 4: Generate clips
        self.callback(stage="clip_generation", progress=0.6)
        proposals = generate_proposals(analysis)
        
        # Stage 5: Process clips (one by one with progress)
        for i, proposal in enumerate(proposals):
            progress = 0.6 + (0.4 * (i + 1) / len(proposals))
            self.callback(stage="processing_clips", progress=progress, clip=i+1)
            
            clip_file = process_clip(proposal, video_file)
            
            # Emit clip immediately (progressive output)
            self.callback(stage="clip_ready", clip_file=clip_file)
        
        self.callback(stage="complete", progress=1.0)
```

#### 13.2.4 Resource Management

```python
class ResourceManager:
    def __init__(self, max_memory_mb=4096, max_concurrent_videos=1):
        self.max_memory = max_memory_mb * 1024 * 1024
        self.max_concurrent = max_concurrent_videos
        self.semaphore = asyncio.Semaphore(max_concurrent_videos)
    
    async def process_with_limits(self, video_file):
        async with self.semaphore:
            # Check available memory
            if self.get_available_memory() < self.max_memory:
                await self.wait_for_resources()
            
            # Process video
            return await process_video(video_file)
    
    def get_available_memory(self):
        import psutil
        return psutil.virtual_memory().available
    
    async def wait_for_resources(self):
        while self.get_available_memory() < self.max_memory:
            await asyncio.sleep(1)
```

### 13.3 API Cost Optimization

#### 13.3.1 Cost Estimation

For a 1-hour video:

| Component | Usage | Cost |
|-----------|-------|------|
| Transcription (Local Whisper) | 1 hour audio | **FREE** |
| Gemini-1.5-Pro (analysis) | 4 agents × 5K tokens | $0.07 |
| Gemini-1.5-Pro (proposals) | 1 call × 8K tokens | $0.05 |
| Gemini-1.5-Pro (validation) | 1 call × 4K tokens | $0.03 |
| **Total (Gemini Pro)** | - | **~$0.15** |

**Using Gemini-1.5-Flash (even cheaper)**:
| Component | Usage | Cost |
|-----------|-------|------|
| Transcription (Local Whisper) | 1 hour audio | **FREE** |
| Gemini-1.5-Flash (all calls) | ~17K total tokens | **~$0.05** |
| **Total (Gemini Flash)** | - | **~$0.05** |

**Cost Comparison**:
- **Clipper (Open Source + Gemini Pro)**: $0.15/video
- **Clipper (Open Source + Gemini Flash)**: $0.05/video
- **OpenAI-based solution**: $0.71/video
- **Savings**: 79-93% cost reduction!

**Free Tier**:
- Gemini API offers generous free tier
- 60 requests per minute
- Sufficient for testing and small-scale use

**Cost Reduction Strategies**:
1. **Use local Whisper** (already FREE - no API costs!)
2. **Cache transcripts** (avoid re-processing same video)
3. **Use Gemini-1.5-Flash** for faster/cheaper analysis (67% cheaper than Pro)
4. **Batch API calls** where possible
5. **Use smaller Whisper models** (tiny/base) for faster processing

#### 13.3.2 Rate Limiting

```python
from ratelimit import limits, sleep_and_retry

class RateLimitedAPIClient:
    @sleep_and_retry
    @limits(calls=50, period=60)  # 50 calls per minute
    def call_openai_api(self, *args, **kwargs):
        return openai.ChatCompletion.create(*args, **kwargs)
    
    @sleep_and_retry
    @limits(calls=10, period=60)  # 10 transcriptions per minute
    def call_whisper_api(self, audio_file):
        return openai.Audio.transcribe("whisper-1", audio_file)
```

### 13.4 Scalability Considerations

#### For Production Deployment:

1. **Queue-Based Processing**:
   - Use Celery + Redis for async job queue
   - Handle multiple videos concurrently
   - Prioritize jobs based on user tier

2. **Distributed Processing**:
   - Separate transcription, analysis, and video processing workers
   - Scale workers independently based on bottlenecks

3. **Storage Optimization**:
   - Use object storage (S3, GCS) for videos
   - CDN for clip delivery
   - Database for metadata (PostgreSQL)

4. **Monitoring**:
   - Track processing times per stage
   - Monitor API costs and usage
   - Alert on failures and bottlenecks

---

## 14. Quality Assurance

### 14.1 Validation Pipeline

```mermaid
flowchart TD
    Proposal[Clip Proposal] --> Completeness{Completeness<br/>Check}
    Completeness -->|Pass| Context{Context<br/>Independence}
    Completeness -->|Fail| Reject[Reject/Revise]
    
    Context -->|Pass| Duration{Duration<br/>Check}
    Context -->|Fail| Reject
    
    Duration -->|Pass| AudioSync{Audio-Video<br/>Sync}
    Duration -->|Fail| Reject
    
    AudioSync -->|Pass| Engagement{Engagement<br/>Check}
    AudioSync -->|Fail| Reject
    
    Engagement -->|Pass| Platform{Platform<br/>Compliance}
    Engagement -->|Fail| Reject
    
    Platform -->|Pass| Approve[Approve Clip]
    Platform -->|Fail| Reject
    
    Reject --> Feedback[Generate Feedback]
    Feedback --> NextCandidate[Select Next Candidate]
```

### 14.2 Quality Checks

#### 14.2.1 Completeness Validation

```python
def validate_completeness(clip, transcript):
    """
    Ensure clip is contextually complete.
    """
    checks = {
        "starts_at_sentence_boundary": False,
        "ends_at_sentence_boundary": False,
        "no_dangling_references": False,
        "complete_thought": False
    }
    
    # Get clip text
    clip_text = get_text_for_timerange(transcript, clip.start_time, clip.end_time)
    
    # Check sentence boundaries
    if clip_text[0].isupper() and clip_text[-1] in '.!?':
        checks["starts_at_sentence_boundary"] = True
        checks["ends_at_sentence_boundary"] = True
    
    # Check for dangling references (pronouns without antecedents)
    if not has_unresolved_references(clip_text):
        checks["no_dangling_references"] = True
    
    # Check for complete thought (no mid-argument cuts)
    if is_complete_thought(clip_text):
        checks["complete_thought"] = True
    
    score = sum(checks.values()) / len(checks) * 100
    return score, checks
```

#### 14.2.2 Audio-Video Sync Validation

```python
def validate_audio_sync(clip_file):
    """
    Ensure audio and video are in sync.
    """
    import av
    
    container = av.open(clip_file)
    video_stream = container.streams.video[0]
    audio_stream = container.streams.audio[0]
    
    video_duration = video_stream.duration * video_stream.time_base
    audio_duration = audio_stream.duration * audio_stream.time_base
    
    sync_diff = abs(video_duration - audio_duration)
    
    if sync_diff < 0.05:  # < 50ms difference
        return 100, "Perfect sync"
    elif sync_diff < 0.1:  # < 100ms
        return 90, "Good sync"
    else:
        return 0, f"Sync error: {sync_diff:.3f}s difference"
```

#### 14.2.3 Platform Compliance Check

```python
def validate_platform_compliance(clip_file, platform):
    """
    Ensure clip meets platform requirements.
    """
    requirements = get_platform_requirements(platform)
    
    # Get clip properties
    duration = get_video_duration(clip_file)
    width, height = get_video_dimensions(clip_file)
    file_size = os.path.getsize(clip_file)
    codec_info = get_codec_info(clip_file)
    
    checks = {
        "duration": requirements['min_duration'] <= duration <= requirements['max_duration'],
        "aspect_ratio": (width / height) == (9 / 16),
        "file_size": file_size <= requirements['max_file_size'],
        "video_codec": codec_info['video_codec'] == requirements['video_codec'],
        "audio_codec": codec_info['audio_codec'] == requirements['audio_codec'],
        "resolution": height == 1920 and width == 1080
    }
    
    score = sum(checks.values()) / len(checks) * 100
    issues = [k for k, v in checks.items() if not v]
    
    return score, issues
```

### 14.3 Error Handling

#### 14.3.1 Common Errors and Recovery

| Error | Cause | Recovery Strategy |
|-------|-------|------------------|
| Transcription failed | Poor audio quality, API error | Retry with different Whisper model, enhance audio |
| No clips generated | Low-quality content, too short video | Lower quality threshold, adjust duration range |
| API rate limit | Too many requests | Exponential backoff, queue requests |
| Video encoding failed | Codec issues, corrupted file | Try different codec, validate input file |
| Out of memory | Large video file | Process in chunks, reduce concurrent operations |
| Audio-video desync | Cutting error | Re-cut with longer padding, use keyframes |

#### 14.3.2 Error Recovery Implementation

```python
class ErrorRecovery:
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=60),
        retry=retry_if_exception_type((APIError, RateLimitError))
    )
    def robust_api_call(self, func, *args, **kwargs):
        try:
            return func(*args, **kwargs)
        except RateLimitError as e:
            logger.warning(f"Rate limit hit, backing off: {e}")
            raise
        except APIError as e:
            logger.error(f"API error: {e}")
            raise
    
    def handle_transcription_failure(self, video_file):
        # Attempt 1: Enhance audio
        enhanced_audio = enhance_audio(video_file)
        try:
            return transcribe(enhanced_audio)
        except Exception as e:
            logger.error(f"Enhanced transcription failed: {e}")
        
        # Attempt 2: Use different Whisper model
        try:
            return transcribe(video_file, model="whisper-large")
        except Exception as e:
            logger.error(f"All transcription attempts failed: {e}")
            raise
    
    def handle_no_clips_generated(self, analysis, config):
        # Lower quality threshold
        config.quality_threshold *= 0.8
        logger.info(f"No clips found, lowering threshold to {config.quality_threshold}")
        
        # Try with relaxed constraints
        proposals = generate_proposals(analysis, config)
        
        if not proposals:
            # Generate at least one clip from best segment
            best_segment = find_best_segment(analysis)
            return [create_forced_clip(best_segment)]
        
        return proposals
```

### 14.4 Quality Metrics Dashboard

For each processing job, track:

- **Success Rate**: % of clips that pass validation
- **Average Scores**: Mean composite score across all clips
- **Processing Time**: Total time and per-stage breakdowns
- **API Costs**: Actual costs incurred
- **Error Rate**: % of videos that failed processing

---

## 15. Implementation Phases

### Phase 1: Core Pipeline (Weeks 1-2)

**Goal**: Basic end-to-end pipeline with hardcoded logic.

**Deliverables**:
- CLI skeleton with basic commands
- Audio extraction from video (FFmpeg)
- Transcription integration (Whisper API)
- Basic clip extraction (hardcoded timestamps)
- Simple output structure

**Tasks**:
1. Set up project structure and dependencies
2. Implement video/audio extraction
3. Integrate OpenAI Whisper API
4. Create basic clip cutting functionality
5. Generate simple metadata

**Success Criteria**:
- Can process a video and generate clips
- Clips are playable MP4 files
- Transcript is accurate

### Phase 2: AI Analysis (Weeks 3-4)

**Goal**: Implement LLM-powered content analysis.

**Deliverables**:
- Agent orchestration framework
- All 7 agent prompts implemented
- Analysis pipeline (content, emotion, topic, engagement)
- Scoring system

**Tasks**:
1. Design agent prompt templates
2. Implement agent communication framework
3. Build Content Analysis Agent
4. Build Emotion Detection Agent
5. Build Topic Segmentation Agent
6. Build Engagement Hook Agent
7. Implement scoring algorithms

**Success Criteria**:
- Agents produce structured JSON output
- Analysis identifies key moments correctly
- Scores correlate with human judgment

### Phase 3: Intelligent Selection (Weeks 5-6)

**Goal**: Multi-agent clip proposal and validation.

**Deliverables**:
- Clip Proposal Agent
- Quality Assurance Agent
- Clip selection algorithm
- Deduplication and ranking

**Tasks**:
1. Implement Clip Proposal Agent
2. Implement QA Agent
3. Build candidate generation logic
4. Implement boundary refinement
5. Build scoring and ranking system
6. Add deduplication logic

**Success Criteria**:
- Generated clips are contextually complete
- Clips rank correctly by quality
- No overlapping clips

### Phase 4: Post-Processing (Weeks 7-8)

**Goal**: Platform-specific formatting and polishing.

**Deliverables**:
- Aspect ratio conversion
- Platform presets (Instagram, YouTube, TikTok)
- Caption generation and overlay
- Batch processing support
- HTML report generation

**Tasks**:
1. Implement smart cropping for aspect ratio
2. Build platform-specific optimizers
3. Create caption generation system
4. Add caption overlay functionality
5. Implement batch processing
6. Create output report generator

**Success Criteria**:
- Clips meet all platform requirements
- Captions are synced and readable
- Batch processing works reliably

### Phase 5: Polish & Optimization (Weeks 9-10)

**Goal**: Performance, error handling, and user experience.

**Deliverables**:
- Caching system
- Parallel processing
- Error handling and recovery
- Progress reporting
- Documentation

**Tasks**:
1. Implement transcript caching
2. Add parallel clip processing
3. Build comprehensive error handling
4. Add progress bars and status updates
5. Write user documentation
6. Create example videos and tutorials

**Success Criteria**:
- Processing time reduced by 30-50%
- Graceful handling of all common errors
- Clear user feedback throughout process

---

## 16. Future Enhancements

### 16.1 Near-Term (Next 3-6 months)

**Multi-Language Support**:
- Extend Whisper to support 50+ languages
- Localize agent prompts for non-English content
- Generate multilingual captions

**Custom Branding**:
- Add logo overlays
- Custom caption styles and fonts
- Brand color schemes
- Intro/outro templates

**A/B Testing**:
- Generate multiple variations of each clip
- Test different titles, openings, durations
- Provide performance predictions

**Web Dashboard**:
- Visual interface for clip review
- Drag-and-drop video upload
- One-click publishing to platforms
- Analytics and performance tracking

### 16.2 Mid-Term (6-12 months)

**Real-Time Processing**:
- Process livestreams in real-time
- Generate clips as video is recording
- Automated posting to social media

**Advanced Editing**:
- Smooth transitions between clips
- Background music integration
- B-roll insertion
- Motion graphics overlays

**Content Strategy AI**:
- Recommend posting schedules
- Suggest hashtags and titles
- Predict clip performance
- Audience targeting recommendations

**API Service**:
- RESTful API for programmatic access
- Webhook notifications
- Bulk processing endpoints
- Cloud hosting option

### 16.3 Long-Term (1-2 years)

**Multimodal Analysis**:
- Visual scene detection (not just audio)
- Facial expression analysis
- Object recognition
- Screen text extraction (for tutorials)

**Voice Cloning**:
- Generate voiceovers for clips
- Translate and dub clips in other languages
- Fix audio issues with AI voice

**Personalization**:
- Learn from user feedback
- Adapt to user's content style
- Custom metric weights per creator

**Marketplace**:
- Template marketplace for styles
- Share and sell custom presets
- Community-contributed prompts

**Mobile App**:
- iOS and Android apps
- On-device processing (for privacy)
- Social media integration

---

## Appendix A: API Reference

### Faster-Whisper (Local Transcription)

#### Installation
```bash
# CPU-only
pip install faster-whisper

# With GPU support (NVIDIA CUDA)
pip install faster-whisper torch
```

#### Basic Usage
```python
from faster_whisper import WhisperModel

# Initialize model
model = WhisperModel(
    model_size_or_path="base",  # tiny, base, small, medium, large-v2, large-v3
    device="cpu",  # or "cuda" for GPU
    compute_type="int8"  # int8 for CPU, float16 for GPU
)

# Transcribe
segments, info = model.transcribe(
    "audio.wav",
    word_timestamps=True,  # Enable word-level timestamps
    language="en"  # Or None for auto-detection
)

# Process results
for segment in segments:
    print(f"[{segment.start:.2f}s -> {segment.end:.2f}s] {segment.text}")
    for word in segment.words:
        print(f"  {word.word} ({word.start:.2f}s - {word.end:.2f}s)")
```

#### Model Sizes and Performance
| Model | Parameters | CPU Speed | GPU Speed | Quality | RAM |
|-------|------------|-----------|-----------|---------|-----|
| tiny | 39M | ~10x realtime | ~50x realtime | Good | 1GB |
| base | 74M | ~7x realtime | ~40x realtime | Better | 1GB |
| small | 244M | ~4x realtime | ~20x realtime | Great | 2GB |
| medium | 769M | ~2x realtime | ~10x realtime | Excellent | 5GB |
| large-v3 | 1550M | ~1x realtime | ~5x realtime | Best | 10GB |

**Recommendation**: Use **base** for good balance of speed/quality, or **small** for best quality without large models.

### Google Gemini API

#### Installation
```bash
pip install google-generativeai
```

#### Setup
```python
import google.generativeai as genai

# Configure API key
genai.configure(api_key="YOUR_API_KEY")
```

#### Basic Usage (Agent Calls)
```python
# Initialize model
model = genai.GenerativeModel(
    model_name="gemini-1.5-pro",  # or "gemini-1.5-flash"
    generation_config={
        "temperature": 0.5,
        "max_output_tokens": 2000,
    }
)

# Generate content
response = model.generate_content(PROMPT)
result = json.loads(response.text)
```

#### JSON Mode
```python
# For structured JSON output
prompt = """
You must respond with valid JSON only.

Task: Analyze this transcript...

Output format:
{
  "key": "value"
}
"""

response = model.generate_content(prompt)
data = json.loads(response.text)
```

#### Model Options
| Model | Speed | Cost | Quality | Use Case |
|-------|-------|------|---------|----------|
| gemini-1.5-flash | Very Fast | Lowest | Excellent | High-speed analysis, cost-sensitive |
| gemini-1.5-pro | Fast | Low | Best | Highest quality analysis |

**Recommendation**: Use **gemini-1.5-pro** for best results, or **gemini-1.5-flash** for 67% cost savings with minimal quality loss.

---

## Appendix B: FFmpeg Commands Reference

#### Extract Audio
```bash
ffmpeg -i video.mp4 -vn -acodec pcm_s16le -ar 16000 -ac 1 audio.wav
```

#### Cut Clip
```bash
ffmpeg -i video.mp4 -ss 120.5 -t 32.8 -c copy clip.mp4
```

#### Convert to 9:16
```bash
ffmpeg -i input.mp4 -vf "crop=ih*9/16:ih" -c:a copy output.mp4
```

#### Add Captions
```bash
ffmpeg -i input.mp4 -vf "subtitles=captions.srt:force_style='FontSize=48'" output.mp4
```

---

## Appendix C: Glossary

- **ASR**: Automatic Speech Recognition
- **LLM**: Large Language Model
- **NLP**: Natural Language Processing
- **Gemini**: Google's multimodal AI model family
- **Whisper**: OpenAI's open-source speech recognition model
- **faster-whisper**: Optimized implementation of Whisper using CTranslate2
- **CTranslate2**: Fast inference engine for Transformer models
- **9:16**: Portrait aspect ratio (1080x1920)
- **SRT**: SubRip subtitle format
- **FFmpeg**: Open-source multimedia processing framework
- **H.264**: Video compression codec
- **AAC**: Audio compression codec
- **CUDA**: NVIDIA's parallel computing platform (for GPU acceleration)

---

## Document Control

**Version**: 2.0  
**Date**: May 7, 2026  
**Status**: Draft  
**Author**: Clipper Development Team  

**Change Log**:
- v2.0 (2026-05-07): Updated to open-source stack with Google Gemini
  - Replaced OpenAI Whisper API with faster-whisper (local, open source)
  - Replaced GPT-4 with Google Gemini (more affordable)
  - Added GPU acceleration support
  - 79-93% cost reduction
  - Focus on localhost deployment
- v1.0 (2024-05-07): Initial specification document

---

*End of Specification Document*
