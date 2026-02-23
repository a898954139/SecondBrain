# Web Crawling Skill for Claude

A comprehensive skill for web scraping, crawling, and data extraction using Crawl4AI - an open-source, AI-friendly web crawler optimized for LLMs and data pipelines.

## Features

✅ **Single & Multi-Page Crawling**: Extract content from single pages or follow links across entire websites  
✅ **Structured Data Extraction**: CSS selectors, XPath, regex, and LLM-based strategies  
✅ **Dynamic Content Handling**: JavaScript execution, infinite scroll, lazy loading  
✅ **AI-Ready Output**: Clean Markdown and JSON optimized for RAG systems and LLMs  
✅ **High Performance**: 6x faster than comparable services with async architecture  
✅ **Flexible Browser Control**: Proxies, sessions, custom headers, user agents  
✅ **No API Keys Required**: Fully local operation (unless using LLM extraction)  

## Installation

### Quick Setup

```bash
# Install the skill
pip install "crawl4ai[all]" --break-system-packages

# Download required models
crawl4ai-download-models

# Install playwright browsers
python -m playwright install --with-deps chromium
```

### Verify Installation

```bash
python -c "import crawl4ai; print('✓ Crawl4AI installed successfully')"
```

### Test with Examples

```bash
# Run basic examples
python examples_basic.py

# Run advanced examples
python examples_advanced.py
```

## Quick Start

### Basic Crawl

```python
import asyncio
from crawl4ai import AsyncWebCrawler

async def basic_crawl():
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun("https://example.com")
        print(result.markdown)

asyncio.run(basic_crawl())
```

### Extract Structured Data

```python
from crawl4ai import JsonCssExtractionStrategy

schema = {
    "name": "Products",
    "baseSelector": ".product-card",
    "fields": [
        {"name": "title", "selector": "h2", "type": "text"},
        {"name": "price", "selector": ".price", "type": "text"}
    ]
}

strategy = JsonCssExtractionStrategy(schema)
```

### Deep Crawl Multiple Pages

```python
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy

strategy = BFSDeepCrawlStrategy(
    max_depth=2,
    max_pages=50,
    include_external=False
)
```

## Common Use Cases

| Use Case | Approach |
|----------|----------|
| **Scrape product listings** | JsonCssExtractionStrategy with product schema |
| **Aggregate news articles** | Deep crawl + CSS extraction |
| **Build training datasets** | Deep crawl + content filtering |
| **Extract documentation** | Deep crawl + relevance filter |
| **Monitor price changes** | Session-based crawl + caching |
| **Scrape social media** | JavaScript execution + dynamic loading |
| **Extract research papers** | LLM-based extraction for complex layouts |
| **Build knowledge base** | RAG-optimized markdown extraction |

## Examples Included

### Basic Examples (`examples_basic.py`)

1. **Simple Page Crawl** - Extract markdown from a webpage
2. **Structured Data Extraction** - Extract items using CSS selectors
3. **Multi-URL Crawling** - Crawl multiple URLs in parallel
4. **Dynamic Content** - Handle JavaScript-loaded content
5. **Save Results** - Export to JSON, Markdown, and HTML

### Advanced Examples (`examples_advanced.py`)

1. **Deep Crawling (BFS)** - Navigate multi-page sites
2. **Streaming Crawl** - Process pages as they're crawled
3. **Filtered Crawling** - Only crawl relevant pages
4. **Documentation Scraper** - Scrape and organize docs
5. **Product Catalog** - Scrape product listings with pagination
6. **News Aggregator** - Collect articles with metadata
7. **Session-Based Crawl** - Maintain state across requests

## Key Capabilities

### Extraction Strategies

- **JsonCssExtractionStrategy**: Fast, structured data via CSS selectors
- **JsonXPathExtractionStrategy**: XPath-based extraction
- **LLMExtractionStrategy**: AI-powered for complex layouts
- **RegexExtractionStrategy**: Pattern matching (emails, phones, etc.)

### Deep Crawling

- **BFSDeepCrawlStrategy**: Breadth-first exploration
- **DFSDeepCrawlStrategy**: Depth-first exploration
- **Filtering**: Content relevance, SEO metadata, custom filters
- **Streaming**: Process pages as they're discovered

### Browser Control

- **Multiple browsers**: Chromium, Firefox, WebKit
- **Proxies**: HTTP/HTTPS/SOCKS5 support
- **User agents**: Custom or randomized
- **Sessions**: Maintain cookies and state
- **JavaScript**: Execute custom scripts

## Performance Tips

1. **Use CSS extraction over LLM** - 10-100x faster and free
2. **Enable caching** - Avoid re-crawling during development
3. **Stream large crawls** - Prevent memory issues
4. **Filter content early** - Use `excluded_tags` and `css_selector`
5. **Limit concurrency** - Adjust based on system resources

## Documentation

- **Skill Reference**: See `SKILL.md` for comprehensive documentation
- **Official Docs**: https://docs.crawl4ai.com/
- **GitHub**: https://github.com/unclecode/crawl4ai
- **Examples**: https://docs.crawl4ai.com/core/examples/

## Troubleshooting

**Playwright not installed**
```bash
python -m playwright install --with-deps chromium
```

**CSS selectors not matching**
```python
# Use debug mode
config = BrowserConfig(headless=False)  # See browser
```

**JavaScript not executing**
```python
# Add wait time
run_config = CrawlerRunConfig(
    wait_for="css:.loaded-content",
    page_timeout=30000
)
```

**Getting blocked**
```python
# Use proxies and custom headers
browser_config = BrowserConfig(
    user_agent="Mozilla/5.0...",
    proxy="http://proxy.example.com:8080"
)
```

## License

This skill is based on the open-source Crawl4AI library (Apache 2.0).  
Attribution to the Crawl4AI project is appreciated but not required.

## Support

- **Issues**: File on GitHub or through Claude's feedback
- **Community**: Join the Crawl4AI Discord (https://discord.gg/jP8KfhDhyN)
- **Documentation**: https://docs.crawl4ai.com/

## Contributing

Contributions are welcome! Please:
1. Test your changes with the example scripts
2. Update documentation as needed
3. Follow the existing code style
4. Add examples for new features

---

**Note**: This skill requires internet access to crawl websites. Respect robots.txt and website terms of service. Add delays between requests to avoid overwhelming servers.
