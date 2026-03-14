# config.py - Final integrated configuration with concurrency and multi-language support

import os
from dotenv import load_dotenv
from enum import Enum
from typing import Dict

load_dotenv()

# ============================================================================
# LLM Configuration (HuggingFace)
# ============================================================================
LLM_MODEL = os.getenv("LLM_MODEL", "meta-llama/Meta-Llama-3-8B-Instruct")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))
HF_API_KEY = os.getenv("HF_API_KEY")

# ============================================================================
# API Keys
# ============================================================================
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# ============================================================================
# Docker Configuration
# ============================================================================
DOCKER_IMAGE = os.getenv("DOCKER_IMAGE", "python:3.11-slim")
DOCKER_TIMEOUT = int(os.getenv("DOCKER_TIMEOUT", "30"))
DOCKER_MEMORY_LIMIT = os.getenv("DOCKER_MEMORY_LIMIT", "512m")
DOCKER_CPU_LIMIT = float(os.getenv("DOCKER_CPU_LIMIT", "1.0"))

# ============================================================================
# Concurrency Configuration
# ============================================================================
MAX_CONCURRENT_TASKS = int(os.getenv("MAX_CONCURRENT_TASKS", "4"))
WORKER_POOL_SIZE = int(os.getenv("WORKER_POOL_SIZE", "4"))
TASK_QUEUE_SIZE = int(os.getenv("TASK_QUEUE_SIZE", "100"))
MAX_CONCURRENT_LLM_CALLS = int(os.getenv("MAX_CONCURRENT_LLM_CALLS", "2"))
ENABLE_TASK_QUEUING = os.getenv("ENABLE_TASK_QUEUING", "true").lower() == "true"

# ============================================================================
# Workflow Configuration
# ============================================================================
MAX_ITERATIONS = int(os.getenv("MAX_ITERATIONS", "3"))
ENABLE_TOOL_USE = os.getenv("ENABLE_TOOL_USE", "true").lower() == "true"
ENABLE_CACHING = os.getenv("ENABLE_CACHING", "true").lower() == "true"
CACHE_TTL = int(os.getenv("CACHE_TTL", "3600"))

# ============================================================================
# Logging
# ============================================================================
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
ENABLE_STRUCTURED_LOGGING = os.getenv("ENABLE_STRUCTURED_LOGGING", "false").lower() == "true"

# ============================================================================
# Programming Language Support
# ============================================================================

class Language(Enum):
    """Supported programming languages"""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    GO = "go"
    RUST = "rust"
    CSHARP = "csharp"
    RUBY = "ruby"
    PHP = "php"
    KOTLIN = "kotlin"

# Docker images for each language
LANGUAGE_DOCKER_IMAGES: Dict[Language, str] = {
    Language.PYTHON: "python:3.11-slim",
    Language.JAVASCRIPT: "node:18-slim",
    Language.TYPESCRIPT: "node:18-slim",
    Language.JAVA: "openjdk:17-slim",
    Language.GO: "golang:1.21-alpine",
    Language.RUST: "rust:latest",
    Language.CSHARP: "mcr.microsoft.com/dotnet/sdk:7.0",
    Language.RUBY: "ruby:3.2-slim",
    Language.PHP: "php:8.2-cli",
    Language.KOTLIN: "openjdk:17-slim",
}

# File extensions for each language
LANGUAGE_FILE_EXTENSIONS: Dict[Language, str] = {
    Language.PYTHON: ".py",
    Language.JAVASCRIPT: ".js",
    Language.TYPESCRIPT: ".ts",
    Language.JAVA: ".java",
    Language.GO: ".go",
    Language.RUST: ".rs",
    Language.CSHARP: ".cs",
    Language.RUBY: ".rb",
    Language.PHP: ".php",
    Language.KOTLIN: ".kt",
}

# Execution commands for each language
LANGUAGE_EXECUTION_COMMANDS: Dict[Language, str] = {
    Language.PYTHON: "python",
    Language.JAVASCRIPT: "node",
    Language.TYPESCRIPT: "npx ts-node",
    Language.JAVA: "java",
    Language.GO: "go run",
    Language.RUST: "cargo run",
    Language.CSHARP: "dotnet run",
    Language.RUBY: "ruby",
    Language.PHP: "php",
    Language.KOTLIN: "kotlinc -script",
}

# System prompts for each language
LANGUAGE_SYSTEM_PROMPTS: Dict[Language, str] = {
    Language.PYTHON: "You are an expert Python developer. Write clean, well-documented, and efficient Python code.",
    Language.JAVASCRIPT: "You are an expert JavaScript developer. Write clean, modern JavaScript ES6+ code with proper error handling.",
    Language.TYPESCRIPT: "You are an expert TypeScript developer. Write strongly-typed, clean TypeScript code.",
    Language.JAVA: "You are an expert Java developer. Write clean, well-structured Java code following best practices.",
    Language.GO: "You are an expert Go developer. Write idiomatic, efficient Go code with proper error handling.",
    Language.RUST: "You are an expert Rust developer. Write safe, efficient Rust code leveraging the type system.",
    Language.CSHARP: "You are an expert C# developer. Write clean C# code following .NET conventions.",
    Language.RUBY: "You are an expert Ruby developer. Write elegant, idiomatic Ruby code.",
    Language.PHP: "You are an expert PHP developer. Write clean, modern PHP code with proper error handling.",
    Language.KOTLIN: "You are an expert Kotlin developer. Write concise, idiomatic Kotlin code.",
}

# ============================================================================
# Performance Monitoring Configuration
# ============================================================================
ENABLE_METRICS = os.getenv("ENABLE_METRICS", "true").lower() == "true"
METRICS_INTERVAL = int(os.getenv("METRICS_INTERVAL", "60"))

# ============================================================================
# Default Language
# ============================================================================
DEFAULT_LANGUAGE = Language[os.getenv("DEFAULT_LANGUAGE", "PYTHON").upper()]

# ============================================================================
# Validation
# ============================================================================
if not HF_API_KEY:
    print("⚠️  Warning: HF_API_KEY not set. LLM features will not work.")
    print("   Set: export HF_API_KEY='your-huggingface-key'")
else:
    print("✓ HuggingFace API key configured")

if not TAVILY_API_KEY:
    print("⚠️  Warning: TAVILY_API_KEY not set. Tool search will be disabled.")
else:
    print("✓ Tavily API key configured")

print(f"✓ Default language: {DEFAULT_LANGUAGE.value}")
print(f"✓ Concurrency: {MAX_CONCURRENT_TASKS} concurrent tasks")
print(f"✓ Languages supported: {len(Language)} languages")
print(f"✓ Caching: {'enabled' if ENABLE_CACHING else 'disabled'}")