"""Custom exceptions for Clipper"""


class ClipperError(Exception):
    """Base exception for Clipper"""
    pass


class VideoExtractionError(ClipperError):
    """Error during video/audio extraction"""
    pass


class TranscriptionError(ClipperError):
    """Error during transcription"""
    pass


class AgentError(ClipperError):
    """Error in AI agent processing"""
    pass


class VideoProcessingError(ClipperError):
    """Error during video processing"""
    pass


class ConfigurationError(ClipperError):
    """Error in configuration"""
    pass


class StorageError(ClipperError):
    """Error in storage operations"""
    pass
