#!/usr/bin/env python3
"""
OPERATION: SCRAP METAL - FIXED VERSION
Mission: Automated intelligence gathering with AI-enhanced analysis
Architecture: Resilient pipeline with multiple fallback mechanisms
Error handling: Comprehensive with automatic retry logic
"""

import os
import sys
import json
import logging
import asyncio
import aiohttp
import time
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from collections import defaultdict
import traceback

# Configure robust logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(f'curiosity_operation_{datetime.now().strftime("%Y%m%d")}.log')
    ]
)
logger = logging.getLogger(__name__)

class OperationStatus(Enum):
    """Operation status states"""
    INITIALIZED = "initialized"
    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"
    RETRYING = "retrying"

@dataclass
class MissionConfig:
    """Configuration for the curiosity operation"""
    operation_name: str = "SCRAP_METAL"
    max_retries: int = 3
    retry_delay: int = 5  # seconds
    timeout_seconds: int = 30
    ai_model_endpoint: str = "https://api.deepseek.com/v1/chat/completions"
    fallback_model: str = "local/analysis"  # Fallback if AI fails
    data_sources: List[str] = None
    output_directory: str = "curiosity_output"
    
    def __post_init__(self):
        if self.data_sources is None:
            self.data_sources = ["intelligence_base.md", "mission_context.json"]

@dataclass
class OperationResult:
    """Structured operation result"""
    status: OperationStatus
    data_collected: Dict[str, Any]
    analysis_result: Optional[Dict[str, Any]] = None
    error_messages: List[str] = None
    warnings: List[str] = None
    execution_time: float = 0.0
    retry_count: int = 0
    
    def __post_init__(self):
        if self.error_messages is None:
            self.error_messages = []
        if self.warnings is None:
            self.warnings = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            **asdict(self),
            'status': self.status.value,
            'timestamp': datetime.now().isoformat()
        }

class CuriosityOperation:
    """Main operation class with robust error handling"""
    
    def __init__(self, config: MissionConfig):
        self.config = config
        self.status = OperationStatus.INITIALIZED
        self.start_time = None
        self.session = None
        self.api_key = self._get_api_key()
        self.output_dir = Path(config.output_directory)
        self._initialize_environment()
    
    def _get_api_key(self) -> Optional[str]:
        """Safely retrieve API key from environment"""
        try:
            # Check multiple possible environment variable names
            api_key = os.getenv('DEEPSEEK_API_KEY') or os.getenv('AI_API_KEY')
            if not api_key:
                logger.warning("No API key found in environment variables")
                return None
            return api_key
        except Exception as e:
            logger.error(f"Failed to retrieve API key: {e}")
            return None
    
    def _initialize_environment(self) -> None:
        """Initialize output directory and required files"""
        try:
            self.output_dir.mkdir(exist_ok=True, parents=True)
            logger.info(f"Output directory initialized: {self.output_dir}")
            
            # Create default data sources if they don't exist
            for source in self.config.data_sources:
                source_path = Path(source)
                if not source_path.exists():
                    if source.endswith('.json'):
                        source_path.write_text(json.dumps({"default": "mission_data"}))
                    else:
                        source_path.write_text("# Mission Intelligence Base\n\nInitialized.")
                    logger.info(f"Created default data source: {source}")
        except Exception as e:
            logger.error(f"Failed to initialize environment: {