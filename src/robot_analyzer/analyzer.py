"""Enhanced analyzer with fuzzy keyword matching and recursive resources."""
from typing import Dict, List, Optional, Any, Set
from pathlib import Path
from .models import RobotFile, Keyword, TestCase, KeywordUsage, normalize_keyword_name
from .parser import RobotParser
from .registry import KeywordRegistry
from .resolver import ResourceResolver, CircularDependencyError
from .exceptions import RobotParserError

class KeywordAnalyzer:

    """Enhanced analyzer with fuzzy matching and recursive resource handling."""
    
    def __init__(self, debug: bool = False):
        self.parser = RobotParser()
        self.registry = KeywordRegistry()
        self.resolver = ResourceResolver(self.parser)
        self.main_files: List[RobotFile] = []
        self.debug = debug
        
        if debug:
            self.resolver.enable_debug()
    
    def analyze_file(self, file_path: str) -> None:
        """Analyze a Robot Framework file and all its resources."""
        try:
            if self.debug:
                print(f"Analyzing file: {file_path}")
            
            # Parse main file
            main_file = self.parser.parse_file(file_path)
            self.main_files.append(main_file)
            
            if self.debug:
                print(f"Found {len(main_file.keywords)} keywords, {len(main_file.resources)} resources")
            
            # Register keywords from main file
            self._register_keywords_from_file(main_file)
            
            # Resolve and parse resource files (with circular dependency handling)
            try:
                resource_files = self.resolver.resolve_resources(main_file)
                if self.debug:
                    print(f"Resolved {len(resource_files)} resource files")
                
                for resource_file in resource_files:
                    self._register_keywords_from_file(resource_file)
                
            except CircularDependencyError as e:
                print(f"Warning: Circular dependency in resources: {e}")
                # Continue with what we have
                resource_files = list(self.resolver.resolved_resources.values())
            
            # Build usage relationships
            all_files = [main_file] + resource_files
            self._build_usage_relationships(all_files)
            
            if self.debug:
                print(f"Total keywords registered: {len(self.registry.keywords)}")
            
        except RobotParserError as e:
            raise e
        except Exception as e:
            raise RobotParserError(f"Failed to analyze file {file_path}: {str(e)}")
    
    def analyze_directory(self, directory_path: str) -> None:
        """Analyze all .robot files in a directory."""
        directory = Path(directory_path)
        self.resolver.add_base_path(str(directory))
        
        robot_files = list(directory.glob("*.robot")) + list(directory.glob("*.txt"))
        
        if self.debug:
            print(f"Found {len(robot_files)} robot files in {directory_path}")
        
        for robot_file in robot_files:
            try:
                self.analyze_file(str(robot_file))
            except RobotParserError as e:
                print(f"Warning: Failed to analyze {robot_file}: {e}")
                continue
    
    def get_keyword_info(
        self,
        keyword_name: str,
        allow_fuzzy: bool = False,
        threshold: float = 0.6,
    ) -> Optional[Dict[str, Any]]:
        """Get comprehensive information about a keyword.

        By default, this performs an exact (normalized) lookup. If allow_fuzzy=True,
        it will fall back to fuzzy matching using the registry's similarity.
        """
        keyword = self.registry.find_keyword(keyword_name)
        if not keyword:
            if not allow_fuzzy:
                return None
            # Fuzzy fallback only when explicitly requested
            fuzzy_matches = self.registry.find_keyword_fuzzy(keyword_name, threshold)
            if not fuzzy_matches:
                return None
            keyword = fuzzy_matches[0]  # Best match

        # Build related keyword lists using registry
        keywords_called = []
        for normalized_name in keyword.calls_keywords:
            called_keyword = self.registry.keywords.get(normalized_name)
            if called_keyword:
                keywords_called.append(called_keyword.name)
            else:
                # Fallback for library/builtin keywords not in registry
                keywords_called.append(self._normalized_to_display(normalized_name))

        keywords_calling = self.registry.get_keywords_calling(keyword.name)

        usage_examples = []
        for usage in keyword.used_in:
            usage_examples.append({
                'location_type': usage.location_type,
                'location_name': usage.location_name,
                'file_path': usage.file_path,
                'line_number': usage.line_number,
                'context_step': usage.context_step,
                'arguments_used': usage.arguments_used
            })

        return {
            'name': keyword.name,
            'normalized_name': keyword.normalized_name,
            'signature': keyword.get_signature(),
            'documentation': keyword.documentation,
            'arguments': keyword.arguments,
            'return_values': keyword.return_values,
            'implementation': keyword.get_code(),
            'keyword_type': keyword.keyword_type,
            'file_path': keyword.file_path,
            'line_number': keyword.line_number,
            'usage_count': keyword.get_usage_count(),
            'usage_examples': usage_examples,
            'keywords_called': keywords_called,
            'keywords_calling': keywords_calling,
            'tags': keyword.tags,
            'timeout': keyword.timeout
        }           
    
    def search_keywords(self, search_term: str) -> List[str]:
        """Search for keywords by name (flexible matching)."""
        return self.registry.search_keywords(search_term)
    
    def search_keywords_fuzzy(self, keyword_name: str, threshold: float = 0.6) -> List[str]:
        """Fuzzy search for keywords (handles typos)."""
        matches = self.registry.find_keyword_fuzzy(keyword_name, threshold)
        return [match.name for match in matches]
    
    def get_keyword_suggestions(self, keyword_name: str) -> List[str]:
        """Get suggestions for misspelled keywords."""
        return self.registry.get_keyword_suggestions(keyword_name)
    
    def get_unused_keywords(self) -> List[str]:
        """Find keywords that are never used."""
        unused = []
        for keyword_name, keyword in self.registry.keywords.items():
            if len(keyword.used_in) == 0:
                unused.append(keyword.name)
        return unused
    
    def _normalized_to_display(self, normalized: str) -> str:
        """Convert a normalized keyword name to a readable display form."""
        if not normalized:
            return normalized
        # Title-case each word: "input text" -> "Input Text"
        return " ".join(w.capitalize() for w in normalized.split())

    def get_keyword_dependencies(self, keyword_name: str) -> Dict[str, List[str]]:
        """Get dependency tree for a keyword."""
        keyword = self.registry.find_keyword(keyword_name)
        if not keyword:
            fuzzy_matches = self.registry.find_keyword_fuzzy(keyword_name)
            if fuzzy_matches:
                keyword = fuzzy_matches[0]
            else:
                return {}

        # Direct dependencies: what this keyword calls
        direct_deps: List[str] = []
        for normalized_name in keyword.calls_keywords:
            dep_keyword = self.registry.keywords.get(normalized_name)
            if dep_keyword:
                direct_deps.append(dep_keyword.name)  # user-defined keyword
            else:
                # Fallback to a nice display for library/builtin keyword
                direct_deps.append(self._normalized_to_display(normalized_name))

        dependencies = {
            "direct_dependencies": sorted(set(direct_deps)),
            "reverse_dependencies": self.registry.get_keywords_calling(keyword.name),
            "all_dependencies": self._get_all_dependencies(keyword.name, set()),
        }
        return dependencies
    
    def validate_keyword_usage(self) -> Dict[str, List[str]]:
        """Validate keyword usage and find potential issues."""
        issues = {
            'unused_keywords': self.get_unused_keywords(),
            'missing_keywords': [],
            'circular_dependencies': []
        }
        
        # Find missing keywords (called but not defined)
        all_defined = set(self.registry.all_normalized_names)
        for keyword in self.registry.keywords.values():
            for called_normalized in keyword.calls_keywords:
                if called_normalized not in all_defined:
                    # Try to find the original name that was called
                    missing_name = called_normalized.replace(' ', '_')  # Common variation
                    if missing_name not in issues['missing_keywords']:
                        issues['missing_keywords'].append(missing_name)
        
        return issues
    
    def _register_keywords_from_file(self, robot_file: RobotFile) -> None:
        """Register all keywords from a robot file."""
        for keyword in robot_file.keywords:
            self.registry.register_keyword(keyword, robot_file.file_path)
            # Extract keywords that this keyword calls
            keyword.extract_called_keywords()
    
    def _build_usage_relationships(self, robot_files: List[RobotFile]) -> None:
        """Build usage relationships between keywords and test cases."""
        for robot_file in robot_files:
            # 1) Test cases → record usage of keywords
            for test_case in robot_file.test_cases:
                test_case.extract_used_keywords()
                self._register_test_case_usage(test_case, robot_file.file_path)

            # 2) Keywords → record calls to other keywords
            for keyword in robot_file.keywords:
                self._register_keyword_usage(keyword, robot_file.file_path)
    
    def _register_test_case_usage(self, test_case: TestCase, file_path: str) -> None:
        """Register keyword usage from test cases."""
        for step_index, step in enumerate(test_case.steps):
            keyword_names = self._extract_keyword_from_step(step)
            for keyword_name in keyword_names:
                usage = KeywordUsage(
                    location_type='test_case',
                    location_name=test_case.name,
                    file_path=file_path,
                    line_number=test_case.line_number + step_index + 1 if test_case.line_number else 0
                )
                usage.context_step = step
                usage.arguments_used = self._extract_arguments_from_step(step)
                
                self.registry.add_keyword_usage(keyword_name, usage)
    
    def _register_keyword_usage(self, keyword: Keyword, file_path: str) -> None:
        """Register keyword usage from other keywords."""
        for step_index, step in enumerate(keyword.steps):
            keyword_names = self._extract_keyword_from_step(step)
            for keyword_name in keyword_names:
                usage = KeywordUsage(
                    location_type='keyword',
                    location_name=keyword.name,
                    file_path=file_path,
                    line_number=keyword.line_number + step_index + 1 if keyword.line_number else 0
                )
                usage.context_step = step
                usage.arguments_used = self._extract_arguments_from_step(step)
                
                self.registry.add_keyword_usage(keyword_name, usage)
    
    def _extract_keyword_from_step(self, step: str) -> List[str]:
        """Extract keyword name from a step."""
        import re
        
        # Remove variable assignments
        step = re.sub(r'^\s*\${[^}]+}\s*=\s*', '', step)
        step = re.sub(r'^\s*@{[^}]+}\s*=\s*', '', step)
        step = re.sub(r'^\s*&{[^}]+}\s*=\s*', '', step)
        step = step.strip()
        
        if not step:
            return []
        
        # Extract the keyword (first part before arguments)
        if '\t' in step:  # Tab separated
            keyword_name = step.split('\t')[0].strip()
        elif '  ' in step:  # Multiple spaces (at least 2)
            keyword_name = re.split(r'\s{2,}', step)[0].strip()
        else:
            keyword_name = step
        
        # Skip common control flow keywords that aren't real keywords
        control_keywords = {
            'if', 'else', 'else if', 'elseif', 'end', 'for', 'while', 
            'try', 'except', 'finally', 'continue for loop', 'exit for loop',
            'return', 'pass execution', 'fail', 'skip', 'run keyword if',
            'run keyword unless', 'run keywords'
        }
        
        if normalize_keyword_name(keyword_name) in control_keywords:
            return []
        
        return [keyword_name] if keyword_name else []
    
    def _extract_arguments_from_step(self, step: str) -> List[str]:
        """Extract arguments from a step."""
        import re
        
        # Remove variable assignments
        step = re.sub(r'^\s*\${[^}]+}\s*=\s*', '', step)
        step = re.sub(r'^\s*@{[^}]+}\s*=\s*', '', step)
        step = re.sub(r'^\s*&{[^}]+}\s*=\s*', '', step)
        step = step.strip()
        
        # Split by multiple spaces or tabs
        if '\t' in step:
            parts = step.split('\t')
        else:
            parts = re.split(r'\s{2,}', step)
        
        if len(parts) > 1:
            return [part.strip() for part in parts[1:] if part.strip()]
        return []
    
    def _get_all_dependencies(self, keyword_name: str, visited: set) -> List[str]:
        """Get all dependencies recursively (avoid circular dependencies)."""
        if keyword_name in visited:
            return []

        visited.add(keyword_name)
        all_deps: List[str] = []

        direct_deps = self.registry.get_keywords_called_by(keyword_name)  # set of normalized names
        for normalized in direct_deps:
            dep_keyword = self.registry.keywords.get(normalized)
            if dep_keyword:
                display = dep_keyword.name
                all_deps.append(display)
                nested = self._get_all_dependencies(display, visited.copy())
                all_deps.extend(nested)
            else:
                # Include library/builtin with display fallback
                display = self._normalized_to_display(normalized)
                all_deps.append(display)

        # Deduplicate while preserving order
        seen = set()
        unique_all_deps = []
        for d in all_deps:
            if d not in seen:
                seen.add(d)
                unique_all_deps.append(d)
        return unique_all_deps
    
    def get_analysis_stats(self) -> Dict[str, Any]:
        """Get analysis statistics."""
        total_keywords = len(self.registry.keywords)
        total_files = len(self.main_files) + len(self.resolver.resolved_resources)
        unused_keywords = len(self.get_unused_keywords())
        
        # Calculate usage statistics
        usage_counts = [kw.get_usage_count() for kw in self.registry.keywords.values()]
        avg_usage = sum(usage_counts) / len(usage_counts) if usage_counts else 0
        
        return {
            'total_keywords': total_keywords,
            'total_files_analyzed': total_files,
            'unused_keywords': unused_keywords,
            'average_keyword_usage': round(avg_usage, 2),
            'most_used_keywords': self._get_most_used_keywords(5),
            'resource_resolution_stats': self.resolver.get_resolution_stats()
        }
    
    def _get_most_used_keywords(self, limit: int) -> List[Dict[str, Any]]:
        """Get the most frequently used keywords."""
        keyword_usage = [(kw.name, kw.get_usage_count()) for kw in self.registry.keywords.values()]
        keyword_usage.sort(key=lambda x: x[1], reverse=True)
        
        return [{'name': name, 'usage_count': count} for name, count in keyword_usage[:limit]]


class KeywordExplainerService:
    """Formats keyword information for LLM consumption."""
    
    def __init__(self, analyzer: KeywordAnalyzer):
        self.analyzer = analyzer
    
    def get_keyword_explanation_context(self, keyword_name: str) -> Optional[str]:
        """Get formatted context for LLM explanation of a keyword."""
        keyword_info = self.analyzer.get_keyword_info(keyword_name)
        if not keyword_info:
            return None
        
        context_parts = []
        
        # Basic keyword information
        context_parts.append(f"KEYWORD: {keyword_info['name']}")
        context_parts.append(f"SIGNATURE: {keyword_info['signature']}")
        
        if keyword_info['documentation']:
            context_parts.append(f"DOCUMENTATION: {keyword_info['documentation']}")
        
        # File location
        if keyword_info['file_path']:
            context_parts.append(f"FILE: {keyword_info['file_path']}")
            if keyword_info['line_number']:
                context_parts.append(f"LINE: {keyword_info['line_number']}")
        
        # Arguments
        if keyword_info['arguments']:
            context_parts.append(f"ARGUMENTS: {', '.join(keyword_info['arguments'])}")
        
        # Return values
        if keyword_info['return_values']:
            context_parts.append(f"RETURNS: {', '.join(keyword_info['return_values'])}")
        
        # Implementation
        if keyword_info['implementation']:
            context_parts.append("IMPLEMENTATION:")
            implementation_lines = keyword_info['implementation'].split('\n')
            for line in implementation_lines:
                if line.strip():
                    context_parts.append(f"    {line}")
        
        # Usage statistics
        context_parts.append(f"USAGE COUNT: {keyword_info['usage_count']}")
        context_parts.append(f"KEYWORD TYPE: {keyword_info['keyword_type']}")
        
        # Usage examples (limit to 3 most relevant)
        if keyword_info['usage_examples']:
            context_parts.append("USAGE EXAMPLES:")
            for i, example in enumerate(keyword_info['usage_examples'][:3]):
                context_parts.append(f"  Example {i+1}:")
                context_parts.append(f"    Location: {example['location_type']} '{example['location_name']}'")
                context_parts.append(f"    File: {example['file_path']}:{example['line_number']}")
                context_parts.append(f"    Step: {example['context_step']}")
                if example['arguments_used']:
                    context_parts.append(f"    Arguments: {', '.join(example['arguments_used'])}")
        
        # Dependencies
        if keyword_info['keywords_called']:
            context_parts.append(f"CALLS KEYWORDS: {', '.join(keyword_info['keywords_called'][:10])}")  # Limit to 10
            if len(keyword_info['keywords_called']) > 10:
                context_parts.append(f"  ... and {len(keyword_info['keywords_called']) - 10} more")
        
        if keyword_info['keywords_calling']:
            context_parts.append(f"CALLED BY KEYWORDS: {', '.join(keyword_info['keywords_calling'][:10])}")  # Limit to 10
            if len(keyword_info['keywords_calling']) > 10:
                context_parts.append(f"  ... and {len(keyword_info['keywords_calling']) - 10} more")
        
        # Additional metadata
        if keyword_info['tags']:
            context_parts.append(f"TAGS: {', '.join(keyword_info['tags'])}")
        
        if keyword_info['timeout']:
            context_parts.append(f"TIMEOUT: {keyword_info['timeout']}")
        
        return "\n".join(context_parts)
    
    def get_keyword_analysis_summary(self, keyword_name: str) -> Optional[Dict[str, Any]]:
        """Get a structured summary for LLM analysis."""
        keyword_info = self.analyzer.get_keyword_info(keyword_name)
        if not keyword_info:
            return None
        
        # Get related keywords with their info (limited to avoid huge payloads)
        related_keywords = {}
        for related_name in keyword_info['keywords_called'][:5]:  # Limit to 5
            related_info = self.analyzer.get_keyword_info(related_name)
            if related_info:
                related_keywords[related_name] = {
                    'signature': related_info['signature'],
                    'documentation': related_info['documentation'],
                    'file_path': related_info['file_path'],
                    'keyword_type': related_info['keyword_type']
                }
        
        # Get calling keywords info
        calling_keywords = {}
        for calling_name in keyword_info['keywords_calling'][:5]:  # Limit to 5
            calling_info = self.analyzer.get_keyword_info(calling_name)
            if calling_info:
                calling_keywords[calling_name] = {
                    'signature': calling_info['signature'],
                    'documentation': calling_info['documentation'],
                    'file_path': calling_info['file_path']
                }
        
        return {
            'keyword': {
                'name': keyword_info['name'],
                'normalized_name': keyword_info.get('normalized_name', ''),
                'signature': keyword_info['signature'],
                'documentation': keyword_info['documentation'],
                'implementation': keyword_info['implementation'],
                'keyword_type': keyword_info['keyword_type'],
                'arguments': keyword_info['arguments'],
                'return_values': keyword_info['return_values']
            },
            'location': {
                'file_path': keyword_info['file_path'],
                'line_number': keyword_info['line_number']
            },
            'usage': {
                'count': keyword_info['usage_count'],
                'examples': keyword_info['usage_examples'][:3],  # Limit examples
                'called_by_count': len(keyword_info['keywords_calling']),
                'calls_count': len(keyword_info['keywords_called'])
            },
            'dependencies': {
                'calls_keywords': keyword_info['keywords_called'][:10],  # Limit to 10
                'called_by_keywords': keyword_info['keywords_calling'][:10],  # Limit to 10
                'related_keywords': related_keywords,
                'calling_keywords': calling_keywords
            },
            'metadata': {
                'tags': keyword_info['tags'],
                'timeout': keyword_info['timeout']
            }
        }
    
    def format_for_llm_prompt(self, keyword_name: str, question: str = "") -> Optional[str]:
        """Format complete context for LLM prompt."""
        context = self.get_keyword_explanation_context(keyword_name)
        if not context:
            return None
        
        prompt_parts = [
            "Please analyze and explain the following Robot Framework keyword:",
            "",
            "=" * 60,
            context,
            "=" * 60,
            "",
            "Please provide a clear explanation including:",
            "1. What this keyword does (purpose and functionality)",
            "2. How to use it properly (syntax, arguments, return values)",
            "3. When and where to use this keyword in test automation",
            "4. Dependencies and relationships with other keywords",
            "5. Best practices and common usage patterns",
            "6. Any important notes, limitations, or considerations"
        ]
        
        if question:
            prompt_parts.extend([
                "",
                f"Specific question to address: {question}"
            ])
        
        prompt_parts.extend([
            "",
            "Please provide a comprehensive yet concise explanation suitable for",
            "both beginners and experienced Robot Framework users."
        ])
        
        return "\n".join(prompt_parts)
    
    def get_keyword_comparison_context(self, keyword_names: List[str]) -> Optional[str]:
        """Get context for comparing multiple keywords."""
        if not keyword_names or len(keyword_names) < 2:
            return None
        
        contexts = []
        for keyword_name in keyword_names:
            context = self.get_keyword_explanation_context(keyword_name)
            if context:
                contexts.append(f"KEYWORD ANALYSIS {len(contexts) + 1}:")
                contexts.append("-" * 40)
                contexts.append(context)
                contexts.append("")
        
        if not contexts:
            return None
        
        comparison_prompt = [
            "KEYWORD COMPARISON ANALYSIS",
            "=" * 60,
            "",
            *contexts,
            "COMPARISON REQUEST:",
            "Please compare and contrast these Robot Framework keywords,",
            "highlighting their differences, similarities, use cases,",
            "and when to choose one over another."
        ]
        
        return "\n".join(comparison_prompt)
    
    def get_usage_pattern_analysis(self, keyword_name: str) -> Optional[Dict[str, Any]]:
        """Get detailed usage pattern analysis for a keyword."""
        keyword_info = self.analyzer.get_keyword_info(keyword_name)
        if not keyword_info:
            return None
        
        usage_examples = keyword_info['usage_examples']
        
        # Analyze usage patterns
        usage_patterns = {
            'test_case_usage': [],
            'keyword_usage': [],
            'setup_teardown_usage': [],
            'common_arguments': {},
            'usage_locations': {}
        }
        
        for usage in usage_examples:
            location_type = usage['location_type']
            
            if location_type == 'test_case':
                usage_patterns['test_case_usage'].append({
                    'test_name': usage['location_name'],
                    'step': usage['context_step'],
                    'arguments': usage['arguments_used']
                })
            elif location_type == 'keyword':
                usage_patterns['keyword_usage'].append({
                    'keyword_name': usage['location_name'],
                    'step': usage['context_step'],
                    'arguments': usage['arguments_used']
                })
            elif location_type in ['setup', 'teardown']:
                usage_patterns['setup_teardown_usage'].append({
                    'type': location_type,
                    'location': usage['location_name'],
                    'step': usage['context_step']
                })
            
            # Track common arguments
            for arg in usage['arguments_used']:
                if arg in usage_patterns['common_arguments']:
                    usage_patterns['common_arguments'][arg] += 1
                else:
                    usage_patterns['common_arguments'][arg] = 1
            
            # Track usage locations (files)
            file_path = usage['file_path']
            if file_path in usage_patterns['usage_locations']:
                usage_patterns['usage_locations'][file_path] += 1
            else:
                usage_patterns['usage_locations'][file_path] = 1
        
        return {
            'keyword_name': keyword_name,
            'total_usage_count': keyword_info['usage_count'],
            'usage_patterns': usage_patterns,
            'most_common_arguments': sorted(
                usage_patterns['common_arguments'].items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:5],
            'primary_usage_files': sorted(
                usage_patterns['usage_locations'].items(),
                key=lambda x: x[1],
                reverse=True
            )[:5]
        }
    
    def generate_keyword_documentation(self, keyword_name: str) -> Optional[str]:
        """Generate comprehensive documentation for a keyword."""
        keyword_info = self.analyzer.get_keyword_info(keyword_name)
        if not keyword_info:
            return None
        
        doc_parts = []
        
        # Title
        doc_parts.append(f"# {keyword_info['name']}")
        doc_parts.append("")
        
        # Basic info
        doc_parts.append("## Overview")
        if keyword_info['documentation']:
            doc_parts.append(keyword_info['documentation'])
        else:
            doc_parts.append("*No documentation available.*")
        doc_parts.append("")
        
        # Signature
        doc_parts.append("## Signature")
        doc_parts.append(f"```robot")
        doc_parts.append(keyword_info['signature'])
        doc_parts.append("```")
        doc_parts.append("")
        
        # Arguments
        if keyword_info['arguments']:
            doc_parts.append("## Arguments")
            for arg in keyword_info['arguments']:
                doc_parts.append(f"- `{arg}`")
            doc_parts.append("")
        
        # Return values
        if keyword_info['return_values']:
            doc_parts.append("## Return Values")
            for ret_val in keyword_info['return_values']:
                doc_parts.append(f"- `{ret_val}`")
            doc_parts.append("")
        
        # Implementation
        if keyword_info['implementation']:
            doc_parts.append("## Implementation")
            doc_parts.append("```robot")
            doc_parts.append(keyword_info['implementation'])
            doc_parts.append("```")
            doc_parts.append("")
        
        # Usage statistics
        doc_parts.append("## Usage Statistics")
        doc_parts.append(f"- **Usage Count**: {keyword_info['usage_count']}")
        doc_parts.append(f"- **Keyword Type**: {keyword_info['keyword_type']}")
        if keyword_info['file_path']:
            doc_parts.append(f"- **Defined in**: {keyword_info['file_path']}")
        doc_parts.append("")
        
        # Dependencies
        if keyword_info['keywords_called']:
            doc_parts.append("## Keywords Called")
            for called_kw in keyword_info['keywords_called'][:10]:
                doc_parts.append(f"- {called_kw}")
            if len(keyword_info['keywords_called']) > 10:
                doc_parts.append(f"- *... and {len(keyword_info['keywords_called']) - 10} more*")
            doc_parts.append("")
        
        if keyword_info['keywords_calling']:
            doc_parts.append("## Called By")
            for calling_kw in keyword_info['keywords_calling'][:10]:
                doc_parts.append(f"- {calling_kw}")
            if len(keyword_info['keywords_calling']) > 10:
                doc_parts.append(f"- *... and {len(keyword_info['keywords_calling']) - 10} more*")
            doc_parts.append("")
        
        # Usage examples
        if keyword_info['usage_examples']:
            doc_parts.append("## Usage Examples")
            for i, example in enumerate(keyword_info['usage_examples'][:3]):
                doc_parts.append(f"### Example {i+1}")
                doc_parts.append(f"**Location**: {example['location_type']} '{example['location_name']}'")
                doc_parts.append(f"**File**: `{example['file_path']}:{example['line_number']}`")
                doc_parts.append("")
                doc_parts.append("```robot")
                doc_parts.append(example['context_step'])
                doc_parts.append("```")
                doc_parts.append("")
        
        # Tags and metadata
        if keyword_info['tags'] or keyword_info['timeout']:
            doc_parts.append("## Metadata")
            if keyword_info['tags']:
                doc_parts.append(f"- **Tags**: {', '.join(keyword_info['tags'])}")
            if keyword_info['timeout']:
                doc_parts.append(f"- **Timeout**: {keyword_info['timeout']}")
            doc_parts.append("")
        
        return "\n".join(doc_parts)