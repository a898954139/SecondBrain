#!/usr/bin/env python3
"""
Basic Crawl4AI Examples
Quick examples to test different crawling capabilities
"""

import asyncio
import json
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, BrowserConfig
from crawl4ai import JsonCssExtractionStrategy

# Example 1: Simple page crawl
async def example_basic_crawl():
    """Crawl a page and get markdown content"""
    print("=" * 60)
    print("Example 1: Basic Crawl")
    print("=" * 60)
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun("https://example.com")
        
        if result.success:
            print(f"✓ Title: {result.title}")
            print(f"✓ URL: {result.url}")
            print(f"✓ Content length: {len(result.markdown)} characters")
            print(f"\nFirst 500 characters:")
            print(result.markdown[:500])
        else:
            print(f"✗ Error: {result.error_message}")


# Example 2: Extract structured data
async def example_structured_extraction():
    """Extract structured data using CSS selectors"""
    print("\n" + "=" * 60)
    print("Example 2: Structured Data Extraction")
    print("=" * 60)
    
    # Define schema for Hacker News
    schema = {
        "name": "HackerNews Stories",
        "baseSelector": "tr.athing",
        "fields": [
            {
                "name": "title",
                "selector": "span.titleline > a",
                "type": "text"
            },
            {
                "name": "url",
                "selector": "span.titleline > a",
                "type": "attribute",
                "attribute": "href"
            },
            {
                "name": "rank",
                "selector": "span.rank",
                "type": "text"
            }
        ]
    }
    
    strategy = JsonCssExtractionStrategy(schema)
    config = CrawlerRunConfig(
        extraction_strategy=strategy,
        css_selector="table.itemlist"
    )
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(
            "https://news.ycombinator.com",
            config=config
        )
        
        if result.success and result.extracted_content:
            stories = json.loads(result.extracted_content)
            print(f"\n✓ Extracted {len(stories)} stories\n")
            
            # Show first 5
            for story in stories[:5]:
                print(f"{story.get('rank', '?')}. {story.get('title', 'No title')}")
                print(f"   URL: {story.get('url', 'No URL')}\n")
        else:
            print(f"✗ Error: {result.error_message}")


# Example 3: Multiple URLs
async def example_multi_url():
    """Crawl multiple URLs in parallel"""
    print("\n" + "=" * 60)
    print("Example 3: Multi-URL Crawling")
    print("=" * 60)
    
    urls = [
        "https://example.com",
        "https://www.example.org",
        "https://www.example.net"
    ]
    
    config = CrawlerRunConfig(
        word_count_threshold=10,
        excluded_tags=["nav", "footer"]
    )
    
    async with AsyncWebCrawler() as crawler:
        results = await crawler.arun_many(urls, config=config)
        
        print(f"\n✓ Crawled {len(results)} URLs\n")
        for result in results:
            status = "✓" if result.success else "✗"
            print(f"{status} {result.url}: {result.status_code} - {len(result.markdown)} chars")


# Example 4: Dynamic content with JavaScript
async def example_dynamic_content():
    """Handle pages with JavaScript-loaded content"""
    print("\n" + "=" * 60)
    print("Example 4: Dynamic Content (JavaScript)")
    print("=" * 60)
    
    browser_config = BrowserConfig(
        headless=True,
        java_script_enabled=True
    )
    
    # Wait for content to load
    run_config = CrawlerRunConfig(
        wait_for="css:body",
        page_timeout=10000
    )
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun(
            "https://quotes.toscrape.com/js/",
            config=run_config
        )
        
        if result.success:
            print(f"✓ Successfully crawled JS-heavy page")
            print(f"✓ Content length: {len(result.markdown)} characters")
            print(f"\nFirst 300 characters:")
            print(result.markdown[:300])
        else:
            print(f"✗ Error: {result.error_message}")


# Example 5: Save results to files
async def example_save_results():
    """Crawl and save results in different formats"""
    print("\n" + "=" * 60)
    print("Example 5: Save Results to Files")
    print("=" * 60)
    
    schema = {
        "name": "Example Data",
        "baseSelector": "p",
        "fields": [
            {"name": "text", "type": "text"}
        ]
    }
    
    strategy = JsonCssExtractionStrategy(schema)
    config = CrawlerRunConfig(
        extraction_strategy=strategy,
        screenshot=False  # Set to True if you want screenshots
    )
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun("https://example.com", config=config)
        
        if result.success:
            # Save markdown
            with open("example_output.md", "w", encoding="utf-8") as f:
                f.write(f"# {result.title}\n\n")
                f.write(f"URL: {result.url}\n\n")
                f.write(result.markdown)
            print("✓ Saved markdown to example_output.md")
            
            # Save extracted data as JSON
            if result.extracted_content:
                with open("example_output.json", "w", encoding="utf-8") as f:
                    data = json.loads(result.extracted_content)
                    json.dump(data, f, indent=2, ensure_ascii=False)
                print("✓ Saved structured data to example_output.json")
            
            # Save HTML
            with open("example_output.html", "w", encoding="utf-8") as f:
                f.write(result.cleaned_html)
            print("✓ Saved HTML to example_output.html")
        else:
            print(f"✗ Error: {result.error_message}")


async def main():
    """Run all examples"""
    print("\n" + "="*60)
    print("CRAWL4AI EXAMPLES")
    print("="*60 + "\n")
    
    try:
        # Run examples
        await example_basic_crawl()
        await example_structured_extraction()
        await example_multi_url()
        await example_dynamic_content()
        await example_save_results()
        
        print("\n" + "="*60)
        print("All examples completed!")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"\n✗ Error running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
