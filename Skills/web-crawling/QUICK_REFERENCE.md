# Crawl4AI Quick Reference

## Installation
```bash
pip install "crawl4ai[all]" --break-system-packages
crawl4ai-download-models
python -m playwright install --with-deps chromium
```

## Basic Usage

### Simple Crawl
```python
async with AsyncWebCrawler() as crawler:
    result = await crawler.arun("https://example.com")
    print(result.markdown)
```

### CSS Extraction
```python
schema = {
    "name": "Items",
    "baseSelector": ".item",
    "fields": [
        {"name": "title", "selector": "h2", "type": "text"},
        {"name": "price", "selector": ".price", "type": "text"},
        {"name": "image", "selector": "img", "type": "attribute", "attribute": "src"}
    ]
}
strategy = JsonCssExtractionStrategy(schema)
config = CrawlerRunConfig(extraction_strategy=strategy)
result = await crawler.arun(url, config=config)
```

### Deep Crawl
```python
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy

strategy = BFSDeepCrawlStrategy(max_depth=2, max_pages=50)
config = CrawlerRunConfig(deep_crawl_strategy=strategy)
result = await crawler.arun(url, config=config)
```

### JavaScript Execution
```python
js_code = """
(async () => {
    document.querySelector('.load-more').click();
    await new Promise(r => setTimeout(r, 2000));
})();
"""
config = CrawlerRunConfig(js_code=[js_code])
```

### Multiple URLs
```python
urls = ["url1", "url2", "url3"]
results = await crawler.arun_many(urls, config=config)
```

## Configuration

### Browser Config
```python
BrowserConfig(
    headless=True,
    browser_type="chromium",  # chromium, firefox, webkit
    user_agent="Mozilla/5.0...",
    proxy="http://proxy:8080",
    viewport_width=1920,
    viewport_height=1080
)
```

### Crawler Config
```python
CrawlerRunConfig(
    cache_mode=CacheMode.ENABLED,
    word_count_threshold=10,
    excluded_tags=["nav", "footer"],
    css_selector="#main-content",
    extraction_strategy=strategy,
    session_id="my-session",
    screenshot=True,
    pdf=True
)
```

## Extraction Strategies

### CSS Selectors
```python
JsonCssExtractionStrategy(schema)
```

### XPath
```python
JsonXPathExtractionStrategy(schema)
```

### LLM-Based
```python
LLMExtractionStrategy(
    llm_config=LLMConfig(provider="openai/gpt-4o-mini"),
    schema=MyModel.model_json_schema(),
    instruction="Extract data as JSON"
)
```

### Regex Patterns
```python
RegexExtractionStrategy(
    pattern=RegexExtractionStrategy.Email | RegexExtractionStrategy.Phone,
    custom={"price": r'\$\d+\.\d{2}'}
)
```

## Result Object

```python
result.success          # bool
result.url              # str
result.title            # str
result.markdown         # str - clean markdown
result.html             # str - raw HTML
result.extracted_content # str - JSON data
result.links            # dict - internal/external
result.media            # dict - images, videos
result.screenshot       # bytes
result.status_code      # int
```

## Common Patterns

### Save to JSON
```python
import json
data = json.loads(result.extracted_content)
with open("output.json", "w") as f:
    json.dump(data, f, indent=2)
```

### Save to CSV
```python
import csv
with open("output.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=data[0].keys())
    writer.writeheader()
    writer.writerows(data)
```

### Error Handling
```python
if result.success:
    # Process result
else:
    print(f"Error: {result.error_message}")
```

### Rate Limiting
```python
for url in urls:
    result = await crawler.arun(url)
    await asyncio.sleep(1)  # 1 second delay
```

## Deep Crawling Filters

### Content Relevance
```python
from crawl4ai.deep_crawling.filters import ContentRelevanceFilter

filter = ContentRelevanceFilter(
    query="machine learning",
    threshold=0.7
)
```

### SEO Filter
```python
from crawl4ai.deep_crawling.filters import SEOFilter

filter = SEOFilter(
    threshold=0.5,
    keywords=["tutorial", "guide"]
)
```

### Combine Filters
```python
from crawl4ai.deep_crawling.filters import FilterChain

chain = FilterChain([filter1, filter2])
strategy = BFSDeepCrawlStrategy(filter_chain=chain)
```

## Cache Modes

```python
CacheMode.ENABLED      # Use cache
CacheMode.BYPASS       # Always fresh
CacheMode.READ_ONLY    # Read only
CacheMode.WRITE_ONLY   # Write only
```

## Tips

✅ Use CSS extraction when possible (faster than LLM)  
✅ Enable caching during development  
✅ Use streaming for large crawls  
✅ Filter content with `excluded_tags`  
✅ Test selectors with `headless=False`  
✅ Add delays between requests  
✅ Use sessions for authenticated pages  
✅ Respect robots.txt  
✅ Monitor resource usage  
✅ Handle errors gracefully  

## Troubleshooting

**Playwright not found**
```bash
python -m playwright install --with-deps chromium
```

**Selectors not working**
```python
config = BrowserConfig(headless=False)  # Debug mode
```

**JavaScript not executing**
```python
config = CrawlerRunConfig(
    wait_for="css:.loaded",
    page_timeout=30000
)
```

**Getting blocked**
```python
BrowserConfig(
    user_agent="custom agent",
    proxy="http://proxy:8080"
)
```

## Resources

- Documentation: https://docs.crawl4ai.com/
- GitHub: https://github.com/unclecode/crawl4ai
- Examples: https://docs.crawl4ai.com/core/examples/
- Discord: https://discord.gg/jP8KfhDhyN
