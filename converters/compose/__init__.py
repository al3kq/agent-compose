"""Docker Compose converter for agent-compose specifications."""

import json
from pathlib import Path
from typing import Any, Dict

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape


class ComposeConverter:
    """Converts agent-compose specs to docker-compose.yml."""
    
    def __init__(self):
        template_dir = Path(__file__).parent
        self._env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'xml']),
            trim_blocks=True,
            lstrip_blocks=True
        )
        self._env.filters['indent'] = self._indent_filter
    
    @staticmethod
    def _indent_filter(text: str, width: int = 4, first: bool = False) -> str:
        """Custom indent filter for YAML formatting."""
        lines = text.split('\n')
        indent = ' ' * width
        
        if first:
            result = [indent + lines[0]]
            result.extend(indent + line for line in lines[1:])
        else:
            result = [lines[0]]
            result.extend(indent + line for line in lines[1:])
        
        return '\n'.join(result)
    
    def convert(self, spec: Dict[str, Any]) -> str:
        """Convert agent-compose spec to docker-compose YAML."""
        # Determine if we need egress proxy
        needs_proxy = any(
            agent.get('permissions', {}).get('egress_allow')
            for agent in spec.get('agents', {}).values()
        )
        
        # Prepare context for template
        context = {
            'agents': spec.get('agents', {}),
            'networks': spec.get('networks', {}),
            'volumes': spec.get('volumes', {}),
            'needs_egress_proxy': needs_proxy
        }
        
        # Render template
        template = self._env.get_template('template.j2')
        return template.render(**context)
    
    def write_agent_configs(self, spec: Dict[str, Any], output_dir: Path) -> None:
        """Write individual agent configuration files."""
        configs_dir = output_dir / 'configs'
        configs_dir.mkdir(exist_ok=True)
        
        for name, agent in spec.get('agents', {}).items():
            config = {
                'name': name,
                'runtime': agent['runtime'],
                'model': agent['model'],
                'goal': agent['goal']
            }
            
            # Add optional fields
            if 'channels' in agent:
                config['channels'] = agent['channels']
            
            if 'permissions' in agent:
                config['permissions'] = agent['permissions']
            
            # Write config file
            config_path = configs_dir / f"{name}.yaml"
            with open(config_path, 'w') as f:
                yaml.dump(config, f, default_flow_style=False, sort_keys=False)

