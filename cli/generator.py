"""High-level compilation pipeline for agent-compose specifications."""

import sys
from pathlib import Path
from typing import Any, Dict, Optional, TextIO

import yaml

from cli.validate import AgentComposeValidator
from converters.compose import ComposeConverter


class AgentComposeGenerator:
    """Orchestrates the compilation from agent-compose to target formats."""
    
    def __init__(self):
        self.validator = AgentComposeValidator()
        self.converters = {
            'compose': ComposeConverter()
        }
    
    def load_spec(self, file_path: Path) -> Dict[str, Any]:
        """Load and validate an agent-compose specification."""
        return self.validator.validate_file(file_path)
    
    def generate(
        self,
        spec_path: Path,
        target: str = 'compose',
        output: Optional[TextIO] = None,
        output_dir: Optional[Path] = None
    ) -> None:
        """Generate target configuration from agent-compose spec.
        
        Args:
            spec_path: Path to agent-compose.yml file
            target: Target format (currently only 'compose')
            output: Output stream for generated config (default: stdout)
            output_dir: Directory for auxiliary files (default: spec directory)
        """
        if output is None:
            output = sys.stdout
        
        if output_dir is None:
            output_dir = spec_path.parent
        
        # Load and validate spec
        spec = self.load_spec(spec_path)
        
        # Get converter
        if target not in self.converters:
            raise ValueError(f"Unknown target: {target}. Available: {list(self.converters.keys())}")
        
        converter = self.converters[target]
        
        # Generate main configuration
        result = converter.convert(spec)
        output.write(result)
        
        # Write auxiliary files if converter supports it
        if hasattr(converter, 'write_agent_configs'):
            converter.write_agent_configs(spec, output_dir)
    
    def validate_generated(self, compose_content: str) -> bool:
        """Validate generated docker-compose content."""
        try:
            # Parse as YAML to check syntax
            yaml.safe_load(compose_content)
            return True
        except yaml.YAMLError:
            return False

