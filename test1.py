"""Complete example demonstrating all features of the Keyword Analyzer."""
import sys
from pathlib import Path

# Add the src directory to path so we can import robot_analyzer
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from robot_analyzer import KeywordAnalyzer, KeywordExplainerService, RobotParserError

def main():
    """Demonstrate all features of the keyword analyzer."""
    try:
        # Create analyzer
        analyzer = KeywordAnalyzer(debug=True)
        
        # Example 1: Analyze a single file
        print("=== ANALYZING ROBOT FILE ===")
        try:
            analyzer.analyze_file('examples/sample_tests.robot')
            print("✓ File analyzed successfully")
        except RobotParserError as e:
            print(f"✗ Failed to analyze file: {e}")
            return
        
        # Example 2: Get analysis statistics
        print("\n=== ANALYSIS STATISTICS ===")
        stats = analyzer.get_analysis_stats()
        print(f"Total keywords: {stats['total_keywords']}")
        print(f"Total files: {stats['total_files_analyzed']}")
        print(f"Unused keywords: {stats['unused_keywords']}")
        print(f"Average usage: {stats['average_keyword_usage']}")
        
        print("\nMost used keywords:")
        for kw in stats['most_used_keywords']:
            print(f"  - {kw['name']}: {kw['usage_count']} uses")
        
        # Example 3: Flexible keyword matching
        print("\n=== FLEXIBLE KEYWORD MATCHING ===")
        keyword_variations = [
            "Login With Valid Credentials",
            "login_with_valid_credentials", 
            "LOGIN  WITH  VALID  CREDENTIALS",
            "login with valid credentials"
        ]
        
        for variation in keyword_variations:
            info = analyzer.get_keyword_info(variation)
            if info:
                print(f"✓ Found: '{variation}' -> '{info['name']}'")
            else:
                print(f"✗ Not found: '{variation}'")
        
        # Example 4: Fuzzy search and suggestions
        print("\n=== FUZZY SEARCH & SUGGESTIONS ===")
        typos = ["Login Usr", "Verfy Page", "Opn Browser"]
        
        for typo in typos:
            fuzzy_results = analyzer.search_keywords_fuzzy(typo)
            suggestions = analyzer.get_keyword_suggestions(typo)
            
            print(f"\nTypo: '{typo}'")
            if fuzzy_results:
                print(f"  Fuzzy matches: {fuzzy_results[:3]}")
            if suggestions:
                print(f"  Suggestions: {suggestions[:3]}")
        
        # Example 5: Keyword dependencies
        print("\n=== KEYWORD DEPENDENCIES ===")
        keyword_name = "Login With Valid Credentials"
        deps = analyzer.get_keyword_dependencies(keyword_name)
        
        if deps:
            print(f"Dependencies for '{keyword_name}':")
            print(f"  Calls: {deps.get('direct_dependencies', [])}")
            print(f"  Called by: {deps.get('reverse_dependencies', [])}")
        
        # Example 6: Usage validation
        print("\n=== USAGE VALIDATION ===")
        validation = analyzer.validate_keyword_usage()
        
        if validation['unused_keywords']:
            print(f"Unused keywords: {validation['unused_keywords']}")
        if validation['missing_keywords']:
            print(f"Missing keywords: {validation['missing_keywords']}")
        
        # Example 7: LLM integration
        print("\n=== LLM INTEGRATION ===")
        explainer = KeywordExplainerService(analyzer)
        
        # Get context for LLM
        context = explainer.get_keyword_explanation_context(keyword_name)
        if context:
            print("LLM Context generated successfully")
            print(f"Context length: {len(context)} characters")
        
        # Get formatted prompt
        llm_prompt = explainer.format_for_llm_prompt(
            keyword_name,
            "How do I use this keyword effectively in my tests?"
        )
        if llm_prompt:
            print("LLM prompt generated successfully")
            print(f"Prompt length: {len(llm_prompt)} characters")
        
        print("\n=== ANALYSIS COMPLETE ===")
        print("All features demonstrated successfully!")
        
    except Exception as e:
        print(f"Error during analysis: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()