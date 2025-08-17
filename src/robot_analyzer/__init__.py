"""Robot Framework Keyword Analyzer Package."""

from .models import (
    RobotFile, 
    TestCase, 
    Keyword, 
    KeywordUsage, 
    normalize_keyword_name
)
from .parser import RobotParser
from .registry import KeywordRegistry
from .resolver import ResourceResolver
from .analyzer import KeywordAnalyzer, KeywordExplainerService
from .exceptions import (
    RobotParserError,
    ResourceNotFoundError,
    CircularDependencyError,
    KeywordNotFoundError,
    InvalidKeywordArgumentsError,
    ParseError
)

__version__ = "1.0.0"
__author__ = "Robot Framework Analyzer Team"

__all__ = [
    # Main classes
    'KeywordAnalyzer',
    'KeywordExplainerService',
    'RobotParser',
    'KeywordRegistry',
    'ResourceResolver',
    
    # Models
    'RobotFile',
    'TestCase', 
    'Keyword',
    'KeywordUsage',
    'normalize_keyword_name',
    
    # Exceptions
    'RobotParserError',
    'ResourceNotFoundError', 
    'CircularDependencyError',
    'KeywordNotFoundError',
    'InvalidKeywordArgumentsError',
    'ParseError',
]