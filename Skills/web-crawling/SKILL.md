---
name: web-crawling
description: "Use this skill whenever the user wants to scrape, crawl, or extract data from websites. Triggers include: requests to 'scrape a website', 'crawl web pages', 'extract data from URLs', 'get content from websites', 'parse HTML', or any task involving automated web data collection. Also use when the user wants to extract structured data (like product listings, articles, tables), navigate dynamic websites with JavaScript, follow links across multiple pages, or gather web content for AI/LLM processing. This skill covers single-page crawling, multi-page deep crawling, data extraction (CSS/XPath/LLM-based), handling dynamic content, session management, and exporting data to various formats."
license: Apache 2.0 - Based on Crawl4AI open-source library
---

# Web Crawling with Crawl4AI

## Overview

Crawl4AI is an open-source, LLM-friendly web crawler built for extracting clean, structured data from websites. It's optimized for AI applications, data pipelines, and large-scale web scraping.

**Key capabilities:**
- **Fast Performance**: 6x faster than comparable services with async architecture
- **AI-Ready Output**: Clean Markdown and structured JSON optimized for LLMs/RAG systems
- **Flexible Extraction**: CSS selectors, XPath, regex, and LLM-based strategies
- **Dynamic Content**: Handles JavaScript-heavy sites, infinite scroll, lazy loading
- **Deep Crawling**: Navigate multi-page sites with BFS/DFS strategies
- **Browser Control**: Session management, proxies, custom headers, user agents
- **No API Keys Required**: Fully local operation (unless using LLM extraction)

## Installation

```bash
# Install crawl4ai with all features
pip install "crawl4ai[all]" --break-system-packages

# Download required models
crawl4ai-download-models

# Install playwright browsers
playwright install
# Or if issues:
python -m playwright install --with-deps chromium
```

**Verify installation:**
```bash
python -c "import crawl4ai; print('Crawl4AI installed successfully')"
```

---

## Quick Reference

| Task | Strategy/Approach |
|------|-------------------|
| Extract text as Markdown | Default behavior - use `result.markdown` |
| Extract structured data (consistent HTML) | `JsonCssExtractionStrategy` with schema |
| Extract from complex/variable layouts | `LLMExtractionStrategy` with instruction |
| Extract patterns (emails, phones, URLs) | `RegexExtractionStrategy` |
| Crawl multiple linked pages | `BFSDeepCrawlStrategy` or `DFSDeepCrawlStrategy` |
| Handle "Load More" buttons | Custom `js_code` parameter |
| Handle infinite scroll | `virtual_scroll=True` parameter |
| Avoid re-crawling | `cache_mode=CacheMode.ENABLED` |
| Use proxies | Set in `BrowserConfig(proxy="http://...")` |
| Extract from authenticated pages | Use `session_id` and hooks for login |

---

## Core Workflow

### 1. Basic Single-Page Crawl

```python
import asyncio
from crawl4ai import AsyncWebCrawler

async def basic_crawl():
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url="https://example.com")
        
        if result.success:
            print(f"Title: {result.title}")
            print(f"Markdown content: {result.markdown[:500]}")
            print(f"Links found: {len(result.links['internal'])}")
        else:
            print(f"Crawl failed: {result.error_message}")

asyncio.run(basic_crawl())
```

### 2. Structured Data Extraction (CSS Selectors)

**When to use**: Website has consistent, predictable HTML structure (e.g., product listings, articles, tables).

```python
import asyncio
import json
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai import JsonCssExtractionStrategy

async def extract_structured_data():
    # Define extraction schema
    schema = {
        "name": "Product Listings",
        "baseSelector": ".product-card",  # Container for each item
        "fields": [
            {
                "name": "title",
                "selector": "h2.product-title",
                "type": "text"
            },
            {
                "name": "price",
                "selector": ".price",
                "type": "text",
                "transform": "strip"  # Optional: lowercase, uppercase, strip
            },
            {
                "name": "image",
                "selector": "img.product-image",
                "type": "attribute",
                "attribute": "src"
            },
            {
                "name": "link",
                "selector": "a.product-link",
                "type": "attribute",
                "attribute": "href"
            },
            {
                "name": "rating",
                "selector": ".rating",
                "type": "text"
            }
        ]
    }
    
    strategy = JsonCssExtractionStrategy(schema, verbose=True)
    config = CrawlerRunConfig(extraction_strategy=strategy)
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(
            url="https://example.com/products",
            config=config
        )
        
        if result.success and result.extracted_content:
            products = json.loads(result.extracted_content)
            print(f"Extracted {len(products)} products")
            for product in products[:3]:  # Show first 3
                print(f"- {product['title']}: {product['price']}")
        else:
            print(f"Extraction failed: {result.error_message}")

asyncio.run(extract_structured_data())
```

**Auto-generate schema from sample HTML:**
```python
from crawl4ai import JsonCssExtractionStrategy, LLMConfig

# One-time cost to generate schema
sample_html = """<div class="product">
    <h2>Laptop</h2>
    <span class="price">$999</span>
</div>"""

# Using OpenAI (requires API key)
schema = JsonCssExtractionStrategy.generate_schema(
    sample_html,
    llm_config=LLMConfig(
        provider="openai/gpt-4o-mini",
        api_token="your-api-key"
    )
)

# Using Ollama (local, free)
schema = JsonCssExtractionStrategy.generate_schema(
    sample_html,
    llm_config=LLMConfig(
        provider="ollama/llama3.3",
        api_token=None
    )
)

# Save schema for reuse
import json
with open("product_schema.json", "w") as f:
    json.dump(schema, f, indent=2)
```

### 3. LLM-Based Extraction

**When to use**: Complex layouts, unstructured content, semantic understanding needed.

```python
import asyncio
import os
from pydantic import BaseModel, Field
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, LLMConfig
from crawl4ai import LLMExtractionStrategy

# Define data model
class Article(BaseModel):
    title: str = Field(description="Article title")
    author: str = Field(description="Author name")
    publish_date: str = Field(description="Publication date")
    summary: str = Field(description="Brief summary of the article")
    main_points: list[str] = Field(description="Key points from the article")

async def llm_extraction():
    llm_config = LLMConfig(
        provider="openai/gpt-4o-mini",
        api_token=os.getenv("OPENAI_API_KEY")
    )
    
    strategy = LLMExtractionStrategy(
        llm_config=llm_config,
        schema=Article.model_json_schema(),
        extraction_type="schema",
        instruction="Extract article information as structured data",
        chunk_token_threshold=4000,  # Max tokens per chunk
        overlap_rate=0.1  # 10% overlap between chunks
    )
    
    config = CrawlerRunConfig(extraction_strategy=strategy)
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(
            url="https://example.com/article",
            config=config
        )
        
        if result.success and result.extracted_content:
            import json
            articles = json.loads(result.extracted_content)
            print(json.dumps(articles, indent=2))

asyncio.run(llm_extraction())
```

**Cost-saving tip**: Use LLM extraction as fallback only:
```python
# Try CSS extraction first (fast, free)
css_result = await crawler.arun(url, config=css_config)

if not css_result.extracted_content or not json.loads(css_result.extracted_content):
    # Fallback to LLM (slow, paid)
    llm_result = await crawler.arun(url, config=llm_config)
```

### 4. Handling Dynamic Content

**JavaScript-heavy pages, "Load More" buttons:**

```python
import asyncio
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode

async def dynamic_content():
    browser_config = BrowserConfig(
        headless=True,
        java_script_enabled=True
    )
    
    # JavaScript to click "Load More" button
    js_code = """
    (async () => {
        const loadMore = document.querySelector('button.load-more');
        if (loadMore) {
            loadMore.click();
            // Wait for content to load
            await new Promise(resolve => setTimeout(resolve, 2000));
        }
    })();
    """
    
    run_config = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        js_code=[js_code],  # Can pass multiple scripts
        wait_for="css:.new-content"  # Wait for selector to appear
    )
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun(
            url="https://example.com/dynamic",
            config=run_config
        )
        print(result.markdown)

asyncio.run(dynamic_content())
```

**Infinite scroll:**
```python
run_config = CrawlerRunConfig(
    virtual_scroll=True,  # Automatically scrolls page
    scroll_delay=0.5,  # Seconds between scrolls
    max_scrolls=10  # Maximum number of scrolls
)
```

### 5. Deep Crawling (Multiple Pages)

**Breadth-First Search (BFS) - explores level by level:**

```python
import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy

async def deep_crawl():
    strategy = BFSDeepCrawlStrategy(
        max_depth=2,  # Starting page + 2 levels
        include_external=False,  # Stay on same domain
        max_pages=50,  # Limit total pages
        score_threshold=0.3  # Minimum relevance score
    )
    
    config = CrawlerRunConfig(deep_crawl_strategy=strategy)
    
    async with AsyncWebCrawler() as crawler:
        # Non-streaming: get all results at end
        result = await crawler.arun(
            url="https://docs.crawl4ai.com",
            config=config
        )
        
        print(f"Crawled {len(result.deep_crawl_urls)} pages")
        for url_info in result.deep_crawl_urls[:5]:
            print(f"- {url_info['url']} (depth: {url_info['depth']})")

asyncio.run(deep_crawl())
```

**Streaming results (for large crawls):**
```python
async def streaming_deep_crawl():
    strategy = BFSDeepCrawlStrategy(
        max_depth=3,
        max_pages=100,
        stream=True  # Enable streaming
    )
    
    config = CrawlerRunConfig(deep_crawl_strategy=strategy)
    
    async with AsyncWebCrawler() as crawler:
        async for result in crawler.arun(
            url="https://example.com",
            config=config
        ):
            if result.success:
                print(f"Crawled: {result.url}")
                # Process each page as it arrives
                # Extract, save to database, etc.

asyncio.run(streaming_deep_crawl())
```

**Filter crawled pages:**
```python
from crawl4ai.deep_crawling.filters import FilterChain, ContentRelevanceFilter, SEOFilter

# Content relevance filter
relevance_filter = ContentRelevanceFilter(
    query="machine learning tutorials",
    threshold=0.7  # Only crawl highly relevant pages
)

# SEO metadata filter
seo_filter = SEOFilter(
    threshold=0.5,
    keywords=["tutorial", "guide", "documentation"]
)

# Combine filters
filter_chain = FilterChain([relevance_filter, seo_filter])

strategy = BFSDeepCrawlStrategy(
    max_depth=2,
    filter_chain=filter_chain
)
```

### 6. Multi-URL Crawling (Parallel)

```python
import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig

async def crawl_multiple_urls():
    urls = [
        "https://example.com/page1",
        "https://example.com/page2",
        "https://example.com/page3"
    ]
    
    config = CrawlerRunConfig(
        cache_mode=CacheMode.ENABLED,  # Cache results
        word_count_threshold=10  # Filter out short content
    )
    
    async with AsyncWebCrawler() as crawler:
        # Automatically manages concurrency based on system resources
        results = await crawler.arun_many(urls, config=config)
        
        for result in results:
            if result.success:
                print(f"✓ {result.url}: {len(result.markdown)} chars")
            else:
                print(f"✗ {result.url}: {result.error_message}")

asyncio.run(crawl_multiple_urls())
```

### 7. Advanced Configuration

**Browser configuration:**
```python
from crawl4ai import BrowserConfig

browser_config = BrowserConfig(
    headless=True,  # Run without visible browser
    browser_type="chromium",  # chromium, firefox, webkit
    user_agent="Mozilla/5.0 (custom agent)",
    proxy="http://proxy.example.com:8080",
    viewport_width=1920,
    viewport_height=1080,
    headers={
        "Accept-Language": "en-US",
        "Custom-Header": "value"
    },
    verbose=True  # Debug output
)
```

**Crawler run configuration:**
```python
from crawl4ai import CrawlerRunConfig, CacheMode

run_config = CrawlerRunConfig(
    # Caching
    cache_mode=CacheMode.ENABLED,  # or BYPASS, READ_ONLY, WRITE_ONLY
    
    # Content filtering
    word_count_threshold=10,  # Minimum words per block
    excluded_tags=["nav", "footer", "aside"],  # Remove these tags
    exclude_external_links=True,
    exclude_social_media_links=True,
    exclude_domains=["ads.example.com"],
    
    # CSS scoping
    css_selector="#main-content",  # Only extract from this element
    
    # JavaScript
    js_code=[js_script1, js_script2],  # Execute JS before extraction
    wait_for="css:.dynamic-content",  # Wait for element
    
    # Session management
    session_id="my-session",  # Reuse browser session
    
    # Screenshot/PDF
    screenshot=True,  # Capture screenshot
    pdf=True,  # Generate PDF
    
    # Extraction strategy
    extraction_strategy=strategy  # JsonCssExtractionStrategy, etc.
)
```

### 8. Session Management & Authentication

**Maintain login state across requests:**

```python
import asyncio
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

async def authenticated_crawl():
    browser_config = BrowserConfig(headless=False)  # See login process
    
    # First request: login
    login_js = """
    (async () => {
        document.querySelector('#username').value = 'myuser';
        document.querySelector('#password').value = 'mypass';
        document.querySelector('button[type=submit]').click();
        await new Promise(resolve => setTimeout(resolve, 2000));
    })();
    """
    
    session_id = "authenticated-session"
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        # Login page
        login_config = CrawlerRunConfig(
            session_id=session_id,
            js_code=[login_js]
        )
        await crawler.arun(
            url="https://example.com/login",
            config=login_config
        )
        
        # Now crawl protected pages with same session
        protected_config = CrawlerRunConfig(session_id=session_id)
        result = await crawler.arun(
            url="https://example.com/dashboard",
            config=protected_config
        )
        print(result.markdown)

asyncio.run(authenticated_crawl())
```

### 9. Exporting Data

**Save to JSON:**
```python
import json

if result.success and result.extracted_content:
    data = json.loads(result.extracted_content)
    
    with open("output.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
```

**Save to CSV:**
```python
import csv
import json

data = json.loads(result.extracted_content)

with open("output.csv", "w", newline="", encoding="utf-8") as f:
    if data:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
```

**Save markdown:**
```python
with open("output.md", "w", encoding="utf-8") as f:
    f.write(result.markdown)
```

---

## Common Patterns & Best Practices

### Pattern Matching with Regex

```python
from crawl4ai import RegexExtractionStrategy

# Built-in patterns
strategy = RegexExtractionStrategy(
    pattern=(
        RegexExtractionStrategy.Email |
        RegexExtractionStrategy.PhoneUS |
        RegexExtractionStrategy.URL
    )
)

# Custom patterns
strategy = RegexExtractionStrategy(
    custom={
        "prices": r'\$\d+\.\d{2}',
        "dates": r'\d{4}-\d{2}-\d{2}',
        "dimensions": r'\d+x\d+x\d+\s*(?:cm|in)'
    }
)
```

### Nested Data Extraction

```python
schema = {
    "name": "Articles with Comments",
    "baseSelector": "article",
    "fields": [
        {
            "name": "title",
            "selector": "h1",
            "type": "text"
        },
        {
            "name": "comments",
            "type": "nested",
            "selector": ".comment",
            "fields": [
                {"name": "author", "selector": ".author", "type": "text"},
                {"name": "text", "selector": ".comment-text", "type": "text"},
                {"name": "date", "selector": ".date", "type": "text"}
            ]
        }
    ]
}
```

### Error Handling

```python
async def robust_crawl(url):
    max_retries = 3
    
    for attempt in range(max_retries):
        try:
            async with AsyncWebCrawler() as crawler:
                result = await crawler.arun(url)
                
                if result.success:
                    return result
                else:
                    print(f"Attempt {attempt + 1} failed: {result.error_message}")
                    
        except Exception as e:
            print(f"Exception on attempt {attempt + 1}: {e}")
            
        if attempt < max_retries - 1:
            await asyncio.sleep(2 ** attempt)  # Exponential backoff
    
    return None
```

### Rate Limiting

```python
import asyncio

async def crawl_with_rate_limit(urls, delay=1.0):
    results = []
    
    async with AsyncWebCrawler() as crawler:
        for url in urls:
            result = await crawler.arun(url)
            results.append(result)
            await asyncio.sleep(delay)  # Wait between requests
    
    return results
```

---

## Troubleshooting

### Common Issues

**Issue**: "Playwright not installed"
```bash
python -m playwright install --with-deps chromium
```

**Issue**: CSS selectors not matching
```python
# Debug mode to see what selectors exist
config = CrawlerRunConfig(verbose=True)
result = await crawler.arun(url, config=config)

# Inspect HTML
print(result.html[:1000])  # First 1000 chars

# Or use browser DevTools
browser_config = BrowserConfig(headless=False)  # See browser
```

**Issue**: JavaScript not executing
```python
# Add wait time
run_config = CrawlerRunConfig(
    js_code=[js_script],
    wait_for="css:.loaded-content",  # Wait for element
    page_timeout=30000  # 30 seconds timeout
)

# Or use sleep in JS
js_code = """
(async () => {
    // ... do something ...
    await new Promise(resolve => setTimeout(resolve, 3000));
})();
"""
```

**Issue**: Too much memory usage
```python
# Use streaming for deep crawls
strategy = BFSDeepCrawlStrategy(stream=True)

# Limit concurrent requests
from crawl4ai.dispatcher import MemoryAdaptiveDispatcher

dispatcher = MemoryAdaptiveDispatcher(max_concurrent=3)
# Use with arun_many
```

**Issue**: Getting blocked by website
```python
browser_config = BrowserConfig(
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)...",
    headers={
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Accept": "text/html,application/xhtml+xml"
    },
    proxy="http://proxy.example.com:8080"
)

# Add random delays
await asyncio.sleep(random.uniform(1, 3))
```

---

## Complete Examples

### Example 1: E-commerce Product Scraper

```python
import asyncio
import json
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, BrowserConfig
from crawl4ai import JsonCssExtractionStrategy

async def scrape_products(category_url):
    schema = {
        "name": "Products",
        "baseSelector": ".product-card",
        "fields": [
            {"name": "title", "selector": "h3", "type": "text"},
            {"name": "price", "selector": ".price", "type": "text"},
            {"name": "rating", "selector": ".stars", "type": "attribute", "attribute": "data-rating"},
            {"name": "image", "selector": "img", "type": "attribute", "attribute": "src"},
            {"name": "link", "selector": "a.product-link", "type": "attribute", "attribute": "href"}
        ]
    }
    
    strategy = JsonCssExtractionStrategy(schema)
    browser_config = BrowserConfig(headless=True, viewport_width=1920)
    run_config = CrawlerRunConfig(
        extraction_strategy=strategy,
        excluded_tags=["nav", "footer", "script"],
        screenshot=True
    )
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun(category_url, config=run_config)
        
        if result.success and result.extracted_content:
            products = json.loads(result.extracted_content)
            
            # Save to file
            with open("products.json", "w") as f:
                json.dump(products, f, indent=2)
            
            print(f"Scraped {len(products)} products")
            return products
        else:
            print(f"Failed: {result.error_message}")
            return []

asyncio.run(scrape_products("https://example.com/category/electronics"))
```

### Example 2: News Article Aggregator

```python
import asyncio
import json
from datetime import datetime
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai import JsonCssExtractionStrategy
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy

async def aggregate_news():
    # Schema for article listing pages
    article_schema = {
        "name": "Articles",
        "baseSelector": "article.news-item",
        "fields": [
            {"name": "headline", "selector": "h2", "type": "text"},
            {"name": "summary", "selector": ".summary", "type": "text"},
            {"name": "author", "selector": ".author", "type": "text"},
            {"name": "date", "selector": "time", "type": "attribute", "attribute": "datetime"},
            {"name": "url", "selector": "a.read-more", "type": "attribute", "attribute": "href"}
        ]
    }
    
    # Deep crawl to find all articles
    deep_strategy = BFSDeepCrawlStrategy(
        max_depth=1,  # Just category pages
        include_external=False,
        max_pages=20
    )
    
    extraction_strategy = JsonCssExtractionStrategy(article_schema)
    
    config = CrawlerRunConfig(
        deep_crawl_strategy=deep_strategy,
        extraction_strategy=extraction_strategy
    )
    
    all_articles = []
    
    async with AsyncWebCrawler() as crawler:
        async for result in crawler.arun("https://news-site.com", config=config):
            if result.success and result.extracted_content:
                articles = json.loads(result.extracted_content)
                all_articles.extend(articles)
    
    # Save with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    with open(f"news_{timestamp}.json", "w") as f:
        json.dump(all_articles, f, indent=2)
    
    print(f"Aggregated {len(all_articles)} articles")

asyncio.run(aggregate_news())
```

### Example 3: Documentation Crawler

```python
import asyncio
import json
from pathlib import Path
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy, FilterChain, ContentRelevanceFilter

async def crawl_documentation(start_url, topic):
    # Filter to only crawl relevant pages
    relevance_filter = ContentRelevanceFilter(
        query=topic,
        threshold=0.6
    )
    
    deep_strategy = BFSDeepCrawlStrategy(
        max_depth=3,
        include_external=False,
        filter_chain=FilterChain([relevance_filter]),
        stream=True  # Stream results
    )
    
    config = CrawlerRunConfig(
        deep_crawl_strategy=deep_strategy,
        css_selector="main, article, .content",  # Main content only
        excluded_tags=["nav", "footer", "aside", "script"]
    )
    
    output_dir = Path("docs_output")
    output_dir.mkdir(exist_ok=True)
    
    async with AsyncWebCrawler() as crawler:
        page_count = 0
        async for result in crawler.arun(start_url, config=config):
            if result.success:
                # Save each page as markdown
                filename = result.url.split("/")[-1] or "index"
                safe_filename = "".join(c for c in filename if c.isalnum() or c in "._- ")
                
                output_path = output_dir / f"{safe_filename}.md"
                with open(output_path, "w") as f:
                    f.write(f"# {result.title}\n\n")
                    f.write(f"URL: {result.url}\n\n")
                    f.write(result.markdown)
                
                page_count += 1
                print(f"Saved {page_count}: {result.url}")
    
    print(f"Crawled {page_count} pages about '{topic}'")

asyncio.run(crawl_documentation("https://docs.example.com", "API authentication"))
```

---

## Performance Optimization

### Caching Strategy

```python
from crawl4ai import CacheMode

# Enable caching for repeated crawls
config = CrawlerRunConfig(cache_mode=CacheMode.ENABLED)

# Force fresh data
config = CrawlerRunConfig(cache_mode=CacheMode.BYPASS)

# Read from cache only (don't crawl if not cached)
config = CrawlerRunConfig(cache_mode=CacheMode.READ_ONLY)

# Write to cache but don't read
config = CrawlerRunConfig(cache_mode=CacheMode.WRITE_ONLY)
```

### Concurrency Control

```python
from crawl4ai.dispatcher import MemoryAdaptiveDispatcher

# Limit concurrent requests
dispatcher = MemoryAdaptiveDispatcher(
    max_concurrent=5,  # Max 5 concurrent crawls
    memory_threshold_percent=80  # Scale down if memory > 80%
)

urls = ["url1", "url2", "url3", ...]
results = await crawler.arun_many(urls, dispatcher=dispatcher)
```

### Chunking for Large Content

```python
from crawl4ai import LLMExtractionStrategy, LLMConfig

strategy = LLMExtractionStrategy(
    llm_config=llm_config,
    chunk_token_threshold=2000,  # Smaller chunks
    overlap_rate=0.2,  # 20% overlap
    apply_chunking=True
)
```

---

## Integration with AI/LLM Workflows

### For RAG (Retrieval Augmented Generation)

```python
async def crawl_for_rag(urls):
    """Crawl websites and prepare content for RAG system"""
    
    config = CrawlerRunConfig(
        # Clean content for RAG
        excluded_tags=["nav", "footer", "aside", "script", "style"],
        word_count_threshold=50,  # Filter short snippets
        exclude_external_links=True
    )
    
    documents = []
    
    async with AsyncWebCrawler() as crawler:
        results = await crawler.arun_many(urls, config=config)
        
        for result in results:
            if result.success:
                documents.append({
                    "url": result.url,
                    "title": result.title,
                    "content": result.markdown,  # Clean markdown
                    "metadata": {
                        "crawled_at": datetime.now().isoformat(),
                        "word_count": len(result.markdown.split())
                    }
                })
    
    return documents
```

### For Training Data

```python
async def collect_training_data(start_url):
    """Collect clean, structured data for model training"""
    
    deep_strategy = BFSDeepCrawlStrategy(
        max_depth=2,
        max_pages=100,
        stream=True
    )
    
    config = CrawlerRunConfig(
        deep_crawl_strategy=deep_strategy,
        word_count_threshold=100  # Quality filter
    )
    
    training_data = []
    
    async with AsyncWebCrawler() as crawler:
        async for result in crawler.arun(start_url, config=config):
            if result.success:
                # Structure for training
                training_data.append({
                    "text": result.markdown,
                    "source": result.url,
                    "length": len(result.markdown),
                    "links": len(result.links["internal"])
                })
    
    return training_data
```

---

## Reference

### Result Object Properties

```python
result = await crawler.arun(url)

# Status
result.success          # bool: Success status
result.status_code      # int: HTTP status code
result.error_message    # str: Error details if failed

# Content
result.url              # str: Final URL (after redirects)
result.title            # str: Page title
result.html             # str: Raw HTML
result.cleaned_html     # str: Cleaned HTML
result.markdown         # str: Markdown version
result.extracted_content # str: Extracted JSON data

# Links
result.links            # dict: {"internal": [...], "external": [...]}
result.media            # dict: Images, videos, audio

# Metadata
result.screenshot       # bytes: Screenshot if requested
result.pdf              # bytes: PDF if requested
result.metadata         # dict: Additional metadata
```

### Key Classes

```python
from crawl4ai import (
    AsyncWebCrawler,           # Main crawler class
    BrowserConfig,             # Browser settings
    CrawlerRunConfig,          # Per-crawl settings
    CacheMode,                 # Cache control enum
    JsonCssExtractionStrategy, # CSS-based extraction
    JsonXPathExtractionStrategy, # XPath-based extraction
    LLMExtractionStrategy,     # LLM-based extraction
    RegexExtractionStrategy,   # Regex patterns
    LLMConfig                  # LLM provider config
)

from crawl4ai.deep_crawling import (
    BFSDeepCrawlStrategy,      # Breadth-first crawl
    DFSDeepCrawlStrategy,      # Depth-first crawl
    FilterChain,               # Combine filters
    ContentRelevanceFilter,    # Filter by content relevance
    SEOFilter                  # Filter by SEO metadata
)
```

---

## Tips & Best Practices

1. **Always use schema-based extraction when possible** - It's faster and cheaper than LLM extraction
2. **Enable caching for development** - Avoid re-crawling during testing
3. **Use streaming for large crawls** - Prevents memory issues
4. **Validate extraction schemas** - Test on sample pages first
5. **Respect robots.txt** - Check website's crawling policies
6. **Add delays between requests** - Avoid overwhelming servers
7. **Handle failures gracefully** - Implement retries and error logging
8. **Filter content early** - Use `excluded_tags` and `css_selector` to reduce noise
9. **Monitor resource usage** - Adjust concurrency based on system capacity
10. **Save intermediate results** - Don't lose data from long-running crawls

---

## Additional Resources

- **Official Documentation**: https://docs.crawl4ai.com/
- **GitHub Repository**: https://github.com/unclecode/crawl4ai
- **Examples**: https://docs.crawl4ai.com/core/examples/
- **Discord Community**: https://discord.gg/jP8KfhDhyN

## License

This skill is based on the open-source Crawl4AI library, licensed under Apache 2.0.
When using Crawl4AI, attribution to the project is appreciated but not required.
