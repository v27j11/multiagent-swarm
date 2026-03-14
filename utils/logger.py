# logger.py - Logging configuration

import logging
from config import LOG_LEVEL

def setup_logging():
    """Setup logging for the application"""
    
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('agent_swarm.log')
        ]
    )
    
    return logging.getLogger(__name__)

logger = setup_logging()
