#!/bin/bash
# Setup script for Crawl4AI Web Crawling Skill

set -e  # Exit on error

echo "================================"
echo "Crawl4AI Setup Script"
echo "================================"
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "✓ Python $python_version"
echo ""

# Install Crawl4AI
echo "Installing Crawl4AI..."
pip install "crawl4ai[all]" --break-system-packages
echo "✓ Crawl4AI installed"
echo ""

# Download models
echo "Downloading required models..."
crawl4ai-download-models
echo "✓ Models downloaded"
echo ""

# Install Playwright browsers
echo "Installing Playwright browsers..."
python3 -m playwright install --with-deps chromium
echo "✓ Playwright browsers installed"
echo ""

# Verify installation
echo "Verifying installation..."
python3 -c "import crawl4ai; print('✓ Crawl4AI import successful')"
echo ""

# Test with a simple crawl
echo "Running quick test..."
python3 << 'EOF'
import asyncio
from crawl4ai import AsyncWebCrawler

async def test():
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun("https://example.com")
        if result.success:
            print("✓ Test crawl successful!")
            print(f"  Title: {result.title}")
            print(f"  Content length: {len(result.markdown)} chars")
        else:
            print(f"✗ Test failed: {result.error_message}")

asyncio.run(test())
EOF

echo ""
echo "================================"
echo "Setup Complete!"
echo "================================"
echo ""
echo "Next steps:"
echo "  1. Run basic examples:    python3 examples_basic.py"
echo "  2. Run advanced examples: python3 examples_advanced.py"
echo "  3. Read SKILL.md for comprehensive documentation"
echo ""
echo "Happy crawling! 🕷️"
