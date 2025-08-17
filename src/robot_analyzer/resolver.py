"""Enhanced resource resolver with circular dependency detection."""
import os
from pathlib import Path
from typing import List, Optional, Set, Dict
from .parser import RobotParser
from .models import RobotFile
from .exceptions import RobotParserError

class CircularDependencyError(RobotParserError):
    """Raised when circular resource dependencies are detected."""
    pass

class ResourceResolver:
    """Enhanced resolver with circular dependency detection."""
    
    def __init__(self, parser: RobotParser):
        self.parser = parser
        self.resolved_resources: Dict[str, RobotFile] = {}  # abs_path -> RobotFile
        self.base_paths: List[Path] = []
        self.resolution_stack: List[str] = []  # Track current resolution path
        self.debug = False
    
    def enable_debug(self) -> None:
        """Enable debug logging."""
        self.debug = True
    
    def add_base_path(self, path: str) -> None:
        """Add a base path for resource resolution."""
        abs_path = Path(path).resolve()
        if abs_path not in self.base_paths:
            self.base_paths.append(abs_path)
    
    def resolve_resources(self, robot_file: RobotFile) -> List[RobotFile]:
        """Resolve all resource files with circular dependency detection."""
        if not robot_file.file_path:
            return []
        
        # Add the directory of the main file as base path
        main_file_dir = Path(robot_file.file_path).parent.resolve()
        self.add_base_path(str(main_file_dir))
        
        # Start resolution from the main file
        main_file_abs = Path(robot_file.file_path).resolve()
        return self._resolve_resources_recursive(robot_file, str(main_file_abs))
    
    def _resolve_resources_recursive(self, robot_file: RobotFile, current_file_path: str) -> List[RobotFile]:
        """Recursively resolve resources with loop detection."""
        resource_files = []
        
        if self.debug:
            print(f"Resolving resources for: {current_file_path}")
        
        for resource_path in robot_file.resources:
            try:
                resolved_file = self._resolve_single_resource(resource_path, current_file_path)
                if resolved_file:
                    resource_files.append(resolved_file)
                    
                    # Recursively resolve resources from this resource file
                    nested_resources = self._resolve_resources_recursive(
                        resolved_file, 
                        resolved_file.file_path
                    )
                    resource_files.extend(nested_resources)
                    
            except CircularDependencyError as e:
                print(f"Circular dependency detected: {e}")
                continue
            except Exception as e:
                print(f"Warning: Failed to resolve resource {resource_path}: {e}")
                continue
        
        return resource_files
    
    def _resolve_single_resource(self, resource_path: str, current_file_path: str) -> Optional[RobotFile]:
        """Resolve a single resource file with circular dependency detection."""
        # Find the absolute path of the resource
        resolved_abs_path = self._find_resource_file(resource_path, current_file_path)
        
        if not resolved_abs_path:
            if self.debug:
                print(f"Resource not found: {resource_path}")
                print(f"Searched in paths: {self.base_paths}")
            return None
        
        # Check for circular dependencies
        if resolved_abs_path in self.resolution_stack:
            cycle_start = self.resolution_stack.index(resolved_abs_path)
            cycle = self.resolution_stack[cycle_start:] + [resolved_abs_path]
            cycle_str = " -> ".join([Path(p).name for p in cycle])
            raise CircularDependencyError(f"Circular dependency: {cycle_str}")
        
        # Check if already resolved
        if resolved_abs_path in self.resolved_resources:
            if self.debug:
                print(f"Resource already resolved (using cache): {resolved_abs_path}")
            return self.resolved_resources[resolved_abs_path]
        
        if self.debug:
            print(f"Parsing resource: {resolved_abs_path}")
        
        # Add to resolution stack to detect cycles
        self.resolution_stack.append(resolved_abs_path)
        
        try:
            # Parse the resource file
            robot_file = self.parser.parse_file(resolved_abs_path)
            
            # Cache the result
            self.resolved_resources[resolved_abs_path] = robot_file
            
            return robot_file
            
        finally:
            # Always remove from stack when done
            if resolved_abs_path in self.resolution_stack:
                self.resolution_stack.remove(resolved_abs_path)
    
    def _find_resource_file(self, resource_path: str, current_file_path: str) -> Optional[str]:
        """Find the absolute path of a resource file."""
        # Try relative to current file first
        current_dir = Path(current_file_path).parent
        relative_path = current_dir / resource_path
        if relative_path.exists():
            return str(relative_path.resolve())
        
        # Try all base paths
        for base_path in self.base_paths:
            full_path = base_path / resource_path
            if full_path.exists():
                return str(full_path.resolve())
        
        # Try as absolute path
        abs_path = Path(resource_path)
        if abs_path.exists():
            return str(abs_path.resolve())
        
        return None
    
    def clear_cache(self) -> None:
        """Clear resolved resources cache."""
        self.resolved_resources.clear()
        self.resolution_stack.clear()
    
    def get_resolution_stats(self) -> Dict[str, int]:
        """Get statistics about resource resolution."""
        return {
            'resolved_count': len(self.resolved_resources),
            'base_paths_count': len(self.base_paths),
            'current_stack_depth': len(self.resolution_stack)
        }