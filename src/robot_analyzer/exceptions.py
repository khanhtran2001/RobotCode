"""Custom exceptions for Robot Framework analyzer."""

class RobotParserError(Exception):
    """Base exception for Robot Framework parsing errors."""
    pass

class ResourceNotFoundError(RobotParserError):
    """Raised when a resource file cannot be found."""
    pass

class CircularDependencyError(RobotParserError):
    """Raised when circular dependencies are detected in resource files."""
    pass

class KeywordNotFoundError(RobotParserError):
    """Raised when a keyword cannot be found."""
    pass

class InvalidKeywordArgumentsError(RobotParserError):
    """Raised when keyword arguments are invalid."""
    pass

class ParseError(RobotParserError):
    """Raised when there's a general parsing error."""
    pass