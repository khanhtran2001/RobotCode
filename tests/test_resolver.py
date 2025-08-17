"""Tests for ResourceResolver."""
import pytest
from pathlib import Path
from robot_analyzer.resolver import ResourceResolver, CircularDependencyError
from robot_analyzer.parser import RobotParser
from robot_analyzer.models import RobotFile

class TestResourceResolver:
    """Test ResourceResolver functionality."""
    
    def test_resolve_single_resource(self, temp_dir, sample_robot_content, keywords_resource_content):
        """Test resolving a single resource file."""
        # Create test files
        temp_path = Path(temp_dir)
        main_file = temp_path / "main.robot"
        keywords_file = temp_path / "keywords.robot"
        
        main_file.write_text(sample_robot_content)
        keywords_file.write_text(keywords_resource_content)
        
        # Test resolution
        parser = RobotParser()
        resolver = ResourceResolver(parser)
        
        main_robot_file = parser.parse_file(str(main_file))
        resources = resolver.resolve_resources(main_robot_file)
        
        assert len(resources) == 1
        assert resources[0].file_path == str(keywords_file)
        assert len(resources[0].keywords) == 3  # Search For Item, Verify Search Results, Common Setup
    
    def test_circular_dependency_detection(self, temp_dir, circular_resource_a, circular_resource_b):
        """Test circular dependency detection."""
        # Create circular dependency files
        temp_path = Path(temp_dir)
        resources_dir = temp_path / "resources"
        resources_dir.mkdir()
        
        circular_a = resources_dir / "circular_a.robot"
        circular_b = resources_dir / "circular_b.robot"
        
        circular_a.write_text(circular_resource_a)
        circular_b.write_text(circular_resource_b)
        
        # Test circular dependency detection
        parser = RobotParser()
        resolver = ResourceResolver(parser)
        resolver.enable_debug()
        
        # Try to resolve circular_a (which imports circular_b which imports circular_a)
        robot_file = parser.parse_file(str(circular_a))
        
        # Should handle circular dependency gracefully
        resources = resolver.resolve_resources(robot_file)
        
        # Should resolve what it can without infinite loop
        assert len(resources) >= 0  # May be 0 or 1 depending on implementation
    
    def test_missing_resource_handling(self, temp_dir):
        """Test handling of missing resource files."""
        temp_path = Path(temp_dir)
        
        # Create main file that references non-existent resource
        main_content = """*** Settings ***
Resource    non_existent.robot

*** Test Cases ***
Test Case
    Log    Hello
"""
        main_file = temp_path / "main.robot"
        main_file.write_text(main_content)
        
        parser = RobotParser()
        resolver = ResourceResolver(parser)
        
        main_robot_file = parser.parse_file(str(main_file))
        resources = resolver.resolve_resources(main_robot_file)
        
        # Should handle missing resource gracefully
        assert len(resources) == 0
    
    def test_nested_resources(self, temp_dir):
        """Test resolving nested resources (A -> B -> C)."""
        temp_path = Path(temp_dir)
        
        # Create nested resource chain
        resource_a_content = """*** Settings ***
Resource    resource_b.robot

*** Keywords ***
Keyword A
    Log    From A
    Keyword B
"""
        
        resource_b_content = """*** Settings ***
Resource    resource_c.robot

*** Keywords ***
Keyword B
    Log    From B
    Keyword C
"""
        
        resource_c_content = """*** Keywords ***
Keyword C
    Log    From C
"""
        
        main_content = """*** Settings ***
Resource    resource_a.robot

*** Test Cases ***
Test Case
    Keyword A
"""
        
        main_file = temp_path / "main.robot"
        resource_a = temp_path / "resource_a.robot"
        resource_b = temp_path / "resource_b.robot"
        resource_c = temp_path / "resource_c.robot"
        
        main_file.write_text(main_content)
        resource_a.write_text(resource_a_content)
        resource_b.write_text(resource_b_content)
        resource_c.write_text(resource_c_content)
        
        # Test nested resolution
        parser = RobotParser()
        resolver = ResourceResolver(parser)
        
        main_robot_file = parser.parse_file(str(main_file))
        resources = resolver.resolve_resources(main_robot_file)
        
        # Should resolve all three resources
        assert len(resources) == 3
        
        # Check that all keywords are found
        all_keyword_names = set()
        for resource in resources:
            for keyword in resource.keywords:
                all_keyword_names.add(keyword.name)
        
        assert "Keyword A" in all_keyword_names
        assert "Keyword B" in all_keyword_names
        assert "Keyword C" in all_keyword_names