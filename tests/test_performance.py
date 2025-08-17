"""Performance tests for the keyword analyzer."""
import pytest
import time
from pathlib import Path
from robot_analyzer import KeywordAnalyzer

class TestPerformance:
    """Performance tests for keyword analyzer."""
    
    def test_large_keyword_set_performance(self, temp_dir):
        """Test performance with large number of keywords."""
        # Generate a large robot file with many keywords
        num_keywords = 1000
        num_test_cases = 100
        
        keywords_content = []
        for i in range(num_keywords):
            keywords_content.append(f"""Keyword {i:04d}
    [Documentation]    Auto-generated keyword {i}
    [Arguments]       ${{arg1}}    ${{arg2}}
    Log    Executing keyword {i}
    Should Be True    True
""")
        
        test_cases_content = []
        for i in range(num_test_cases):
            # Each test case uses 5 random keywords
            used_keywords = [f"    Keyword {j:04d}    arg1    arg2" for j in range(i*5, i*5+5) if j < num_keywords]
            test_case = f"""Test Case {i:04d}
    [Documentation]    Auto-generated test case {i}
{chr(10).join(used_keywords)}
"""
            test_cases_content.append(test_case)
        
        large_content = f"""*** Keywords ***
{chr(10).join(keywords_content)}

*** Test Cases ***
{chr(10).join(test_cases_content)}
"""
        
        # Create file
        temp_path = Path(temp_dir)
        large_file = temp_path / "large.robot"
        large_file.write_text(large_content)
        
        # Measure analysis time
        analyzer = KeywordAnalyzer()
        
        start_time = time.time()
        analyzer.analyze_file(str(large_file))
        analysis_time = time.time() - start_time
        
        print(f"Analysis of {num_keywords} keywords took {analysis_time:.2f} seconds")
        
        # Performance assertions (adjust based on your requirements)
        assert analysis_time < 30.0  # Should complete within 30 seconds
        
        # Verify correctness
        all_keywords = analyzer.registry.get_all_keyword_names()
        assert len(all_keywords) == num_keywords
        
        # Test search performance
        start_time = time.time()
        results = analyzer.search_keywords("Keyword")
        search_time = time.time() - start_time
        
        print(f"Search took {search_time:.4f} seconds")
        assert search_time < 1.0  # Search should be fast
        assert len(results) == num_keywords  # All keywords contain "Keyword"
    
    def test_deep_resource_hierarchy_performance(self, temp_dir):
        """Test performance with deep resource file hierarchy."""
        # Create a deep hierarchy of resource files
        depth = 20
        temp_path = Path(temp_dir)
        
        # Create main file
        main_content = """*** Settings ***
Resource    resource_0.robot

*** Test Cases ***
Deep Test
    Deep Keyword 0
"""
        main_file = temp_path / "main.robot"
        main_file.write_text(main_content)
        
        # Create chain of resource files
        for i in range(depth):
            if i < depth - 1:
                resource_content = f"""*** Settings ***
Resource    resource_{i+1}.robot

*** Keywords ***
Deep Keyword {i}
    [Documentation]    Keyword at depth {i}
    Log    Depth {i}
    Deep Keyword {i+1}
"""
            else:
                # Last resource file
                resource_content = f"""*** Keywords ***
Deep Keyword {i}
    [Documentation]    Keyword at depth {i}
    Log    Final depth {i}
"""
            
            resource_file = temp_path / f"resource_{i}.robot"
            resource_file.write_text(resource_content)
        
        # Measure analysis time
        analyzer = KeywordAnalyzer(debug=True)
        
        start_time = time.time()
        analyzer.analyze_file(str(main_file))
        analysis_time = time.time() - start_time
        
        print(f"Deep hierarchy analysis took {analysis_time:.2f} seconds")
        
        # Should complete in reasonable time
        assert analysis_time < 10.0
        
        # Verify all keywords were found
        all_keywords = analyzer.registry.get_all_keyword_names()
        assert len(all_keywords) == depth
        
        for i in range(depth):
            assert f"Deep Keyword {i}" in all_keywords
    
    def test_fuzzy_search_performance(self, temp_dir):
        """Test performance of fuzzy search with many keywords."""
        # Create many keywords with similar names
        num_keywords = 500
        
        keywords_content = []
        for i in range(num_keywords):
            # Create keywords with variations to test fuzzy matching
            base_names = [
                f"Login User {i:03d}",
                f"Logout User {i:03d}",
                f"Verify Page {i:03d}",
                f"Click Button {i:03d}",
                f"Input Text {i:03d}"
            ]
            
            for base_name in base_names:
                keywords_content.append(f"""{base_name}
    [Documentation]    Auto-generated keyword
    Log    {base_name}
""")
        
        large_content = f"""*** Keywords ***
{chr(10).join(keywords_content)}
"""
        
        # Create file
        temp_path = Path(temp_dir)
        large_file = temp_path / "fuzzy_test.robot"
        large_file.write_text(large_content)
        
        # Analyze
        analyzer = KeywordAnalyzer()
        analyzer.analyze_file(str(large_file))
        
        # Test fuzzy search performance
        search_terms = ["Login Usr", "Verfy Page", "Clck Button", "Inpt Text"]
        
        for search_term in search_terms:
            start_time = time.time()
            results = analyzer.search_keywords_fuzzy(search_term, threshold=0.6)
            search_time = time.time() - start_time
            
            print(f"Fuzzy search for '{search_term}' took {search_time:.4f} seconds")
            assert search_time < 2.0  # Should be reasonably fast
            assert len(results) > 0  # Should find matches
        
        # Test suggestions performance
        start_time = time.time()
        suggestions = analyzer.get_keyword_suggestions("Login Usr")
        suggestion_time = time.time() - start_time
        
        print(f"Getting suggestions took {suggestion_time:.4f} seconds")
        assert suggestion_time < 1.0
        assert len(suggestions) > 0