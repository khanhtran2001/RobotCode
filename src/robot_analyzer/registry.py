"""Enhanced registry with fuzzy keyword matching."""
from typing import Dict, List, Optional, Set
from difflib import SequenceMatcher
from .models import Keyword, KeywordUsage, normalize_keyword_name

class KeywordRegistry:
    """Enhanced registry with flexible keyword matching."""
    
    def __init__(self):
        self.keywords: Dict[str, Keyword] = {}  # normalized_name -> Keyword
        self.keyword_files: Dict[str, str] = {}  # normalized_name -> file_path
        self.files_parsed: Set[str] = set()
        
        # For fuzzy matching
        self.all_normalized_names: List[str] = []
        self.name_to_original: Dict[str, str] = {}  # normalized -> original
        
    def register_keyword(self, keyword: Keyword, file_path: str) -> None:
        """Register a keyword in the registry."""
        normalized_name = keyword.normalized_name
        keyword.file_path = file_path
        
        # Check for conflicts (same normalized name from different files)
        if normalized_name in self.keywords and self.keywords[normalized_name].file_path != file_path:
            print(f"Warning: Keyword '{keyword.name}' conflicts with existing keyword from {self.keywords[normalized_name].file_path}")
        
        self.keywords[normalized_name] = keyword
        self.keyword_files[normalized_name] = file_path
        
        # Update fuzzy matching data
        if normalized_name not in self.all_normalized_names:
            self.all_normalized_names.append(normalized_name)
        self.name_to_original[normalized_name] = keyword.name
    
    def find_keyword(self, keyword_name: str) -> Optional[Keyword]:
        """Find a keyword by name with flexible matching."""
        normalized_name = normalize_keyword_name(keyword_name)
        return self.keywords.get(normalized_name)
    
    def find_keyword_fuzzy(self, keyword_name: str, threshold: float = 0.6) -> List[Keyword]:
        """Find keywords using fuzzy matching for typos/variations."""
        normalized_search = normalize_keyword_name(keyword_name)
        
        # Exact match first
        exact_match = self.keywords.get(normalized_search)
        if exact_match:
            return [exact_match]
        
        # Fuzzy matching
        matches = []
        for normalized_name in self.all_normalized_names:
            similarity = SequenceMatcher(None, normalized_search, normalized_name).ratio()
            if similarity >= threshold:
                matches.append((similarity, self.keywords[normalized_name]))
        
        # Sort by similarity (highest first)
        matches.sort(key=lambda x: x[0], reverse=True)
        return [match[1] for match in matches]
    
    def get_keyword_suggestions(self, keyword_name: str, max_suggestions: int = 5) -> List[str]:
        """Get keyword suggestions for misspelled keywords."""
        normalized_search = normalize_keyword_name(keyword_name)
        
        suggestions = []
        for normalized_name in self.all_normalized_names:
            similarity = SequenceMatcher(None, normalized_search, normalized_name).ratio()
            if similarity > 0.5:  # Lower threshold for suggestions
                original_name = self.name_to_original[normalized_name]
                suggestions.append((similarity, original_name))
        
        # Sort by similarity and return top suggestions
        suggestions.sort(key=lambda x: x[0], reverse=True)
        return [suggestion[1] for suggestion in suggestions[:max_suggestions]]
    
    def search_keywords(self, search_term: str) -> List[str]:
        """Search for keywords containing the search term."""
        normalized_search = normalize_keyword_name(search_term)
        matching_keywords = []
        
        for normalized_name, keyword in self.keywords.items():
            if normalized_search in normalized_name:
                matching_keywords.append(keyword.name)
        
        return sorted(matching_keywords)
    
    def get_keyword_usage(self, keyword_name: str) -> List[KeywordUsage]:
        """Get all usage locations for a keyword."""
        keyword = self.find_keyword(keyword_name)
        if keyword:
            return keyword.used_in
        return []
    
    def add_keyword_usage(self, keyword_name: str, usage: KeywordUsage) -> None:
        """Add a usage location for a keyword."""
        keyword = self.find_keyword(keyword_name)
        if keyword:
            keyword.add_usage(usage)
    
    def get_keywords_called_by(self, keyword_name: str) -> Set[str]:
        """Get all keywords called by a specific keyword."""
        keyword = self.find_keyword(keyword_name)
        if keyword:
            return keyword.calls_keywords
        return set()
    
    def get_keywords_calling(self, keyword_name: str) -> List[str]:
        """Get all keywords that call a specific keyword."""
        normalized_target = normalize_keyword_name(keyword_name)
        callers = []
        
        for kw_name, keyword in self.keywords.items():
            if normalized_target in keyword.calls_keywords:
                callers.append(keyword.name)
        
        return callers
    
    def get_all_keyword_names(self) -> List[str]:
        """Get all registered keyword names (original names)."""
        return [kw.name for kw in self.keywords.values()]
    
    def is_user_keyword(self, keyword_name: str) -> bool:
        """Check if a keyword is user-defined."""
        keyword = self.find_keyword(keyword_name)
        return keyword is not None and keyword.keyword_type == "user"