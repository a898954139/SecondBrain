#!/usr/bin/env python3
"""
Advanced Crawl4AI Examples
Deep crawling, filtering, and complex extraction patterns
"""

import asyncio
import json
from pathlib import Path
from datetime import datetime
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, BrowserConfig, CacheMode
from crawl4ai import JsonCssExtractionStrategy
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy, FilterChain, ContentRelevanceFilter


# Example 1: Deep crawling with BFS
async def example_deep_crawl():
    """Crawl multiple pages following links"""
    print("=" * 60)
    print("Example 1: Deep Crawling (BFS)")
    print("=" * 60)
    
    strategy = BFSDeepCrawlStrategy(
        max_depth=2,  # Initial page + 2 levels
        include_external=False,  # Stay on same domain
        max_pages=10,  # Limit to 10 pages for demo
        stream=False  # Get all results at end
    )
    
    config = CrawlerRunConfig(
        deep_crawl_strategy=strategy,
        word_count_threshold=50
    )
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(
            "https://docs.crawl4ai.com",
            config=config
        )
        
        if result.success:
            crawled_urls = result.deep_crawl_urls or []
            print(f"\n✓ Crawled {len(crawled_urls)} pages")
            
            for i, url_info in enumerate(crawled_urls[:5], 1):
                print(f"{i}. {url_info.get('url', 'Unknown URL')}")
                print(f"   Depth: {url_info.get('depth', 0)}")
                print()
        else:
            print(f"✗ Error: {result.error_message}")


# Example 2: Streaming deep crawl
async def example_streaming_crawl():
    """Stream results as pages are crawled"""
    print("\n" + "=" * 60)
    print("Example 2: Streaming Deep Crawl")
    print("=" * 60)
    
    strategy = BFSDeepCrawlStrategy(
        max_depth=1,
        max_pages=5,
        stream=True  # Enable streaming
    )
    
    config = CrawlerRunConfig(
        deep_crawl_strategy=strategy,
        excluded_tags=["nav", "footer", "aside"]
    )
    
    page_count = 0
    
    async with AsyncWebCrawler() as crawler:
        print("\nStarting streaming crawl...\n")
        
        async for result in crawler.arun("https://example.com", config=config):
            if result.success:
                page_count += 1
                print(f"[{page_count}] {result.url}")
                print(f"    Title: {result.title}")
                print(f"    Length: {len(result.markdown)} chars\n")
        
        print(f"✓ Streamed {page_count} pages")


# Example 3: Filtered crawling
async def example_filtered_crawl():
    """Crawl only relevant pages using content filters"""
    print("\n" + "=" * 60)
    print("Example 3: Filtered Crawling")
    print("=" * 60)
    
    # Filter to only crawl pages relevant to the query
    relevance_filter = ContentRelevanceFilter(
        query="installation setup configuration",
        threshold=0.5  # Only crawl if relevance score > 0.5
    )
    
    strategy = BFSDeepCrawlStrategy(
        max_depth=2,
        max_pages=15,
        filter_chain=FilterChain([relevance_filter])
    )
    
    config = CrawlerRunConfig(deep_crawl_strategy=strategy)
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(
            "https://docs.crawl4ai.com",
            config=config
        )
        
        if result.success:
            crawled_urls = result.deep_crawl_urls or []
            print(f"\n✓ Found {len(crawled_urls)} relevant pages")
            
            for url_info in crawled_urls[:5]:
                print(f"• {url_info.get('url', 'Unknown')}")
        else:
            print(f"✗ Error: {result.error_message}")


# Example 4: Documentation scraper
async def example_documentation_scraper():
    """Scrape documentation and save as organized markdown files"""
    print("\n" + "=" * 60)
    print("Example 4: Documentation Scraper")
    print("=" * 60)
    
    output_dir = Path("docs_output")
    output_dir.mkdir(exist_ok=True)
    
    strategy = BFSDeepCrawlStrategy(
        max_depth=1,
        max_pages=5,  # Limited for demo
        stream=True
    )
    
    config = CrawlerRunConfig(
        deep_crawl_strategy=strategy,
        css_selector="main, article, .content",
        excluded_tags=["nav", "footer", "aside", "script", "style"]
    )
    
    page_count = 0
    
    async with AsyncWebCrawler() as crawler:
        async for result in crawler.arun("https://docs.crawl4ai.com", config=config):
            if result.success:
                # Create filename from URL
                url_parts = result.url.rstrip('/').split('/')
                filename = url_parts[-1] if url_parts[-1] else "index"
                safe_filename = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)
                
                # Save as markdown
                output_path = output_dir / f"{safe_filename}.md"
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(f"# {result.title}\n\n")
                    f.write(f"**Source:** {result.url}\n\n")
                    f.write(f"**Crawled:** {datetime.now().isoformat()}\n\n")
                    f.write("---\n\n")
                    f.write(result.markdown)
                
                page_count += 1
                print(f"✓ Saved: {safe_filename}.md")
    
    print(f"\n✓ Scraped {page_count} documentation pages to {output_dir}/")


# Example 5: Product catalog scraper
async def example_product_scraper():
    """Scrape product listings with pagination"""
    print("\n" + "=" * 60)
    print("Example 5: Product Catalog Scraper")
    print("=" * 60)
    
    # Schema for product data
    schema = {
        "name": "Products",
        "baseSelector": ".product, .product-card, article",
        "fields": [
            {"name": "name", "selector": "h1, h2, h3, .title, .product-title", "type": "text"},
            {"name": "price", "selector": ".price, .cost, [class*='price']", "type": "text"},
            {"name": "description", "selector": ".description, .summary, p", "type": "text"},
            {"name": "image", "selector": "img", "type": "attribute", "attribute": "src"},
            {"name": "link", "selector": "a", "type": "attribute", "attribute": "href"}
        ]
    }
    
    extraction_strategy = JsonCssExtractionStrategy(schema)
    
    # Navigate pagination
    deep_strategy = BFSDeepCrawlStrategy(
        max_depth=1,  # Just pagination pages
        max_pages=3,  # Limit for demo
        stream=False
    )
    
    config = CrawlerRunConfig(
        extraction_strategy=extraction_strategy,
        deep_crawl_strategy=deep_strategy
    )
    
    all_products = []
    
    async with AsyncWebCrawler() as crawler:
        # Note: Using a demo site - replace with actual product site
        result = await crawler.arun(
            "https://scrapeme.live/shop/",
            config=config
        )
        
        if result.success and result.extracted_content:
            products = json.loads(result.extracted_content)
            all_products.extend(products)
    
    if all_products:
        # Save products to JSON
        output_file = "products.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(all_products, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Scraped {len(all_products)} products")
        print(f"✓ Saved to {output_file}")
        
        # Show sample
        print("\nSample products:")
        for product in all_products[:3]:
            print(f"• {product.get('name', 'Unknown')}: {product.get('price', 'N/A')}")
    else:
        print("✗ No products extracted")


# Example 6: News aggregator
async def example_news_aggregator():
    """Aggregate news articles with metadata"""
    print("\n" + "=" * 60)
    print("Example 6: News Aggregator")
    print("=" * 60)
    
    schema = {
        "name": "News Articles",
        "baseSelector": "article, .story, .article-item",
        "fields": [
            {"name": "headline", "selector": "h1, h2, h3, .headline, .title", "type": "text"},
            {"name": "summary", "selector": ".summary, .excerpt, p", "type": "text"},
            {"name": "author", "selector": ".author, .byline, [rel='author']", "type": "text"},
            {"name": "date", "selector": "time, .date, .published", "type": "text"},
            {"name": "category", "selector": ".category, .topic", "type": "text"},
            {"name": "url", "selector": "a", "type": "attribute", "attribute": "href"}
        ]
    }
    
    strategy = JsonCssExtractionStrategy(schema)
    config = CrawlerRunConfig(
        extraction_strategy=strategy,
        excluded_tags=["nav", "footer", "aside", "script"]
    )
    
    async with AsyncWebCrawler() as crawler:
        # Using Hacker News as example
        result = await crawler.arun(
            "https://news.ycombinator.com",
            config=config
        )
        
        if result.success and result.extracted_content:
            articles = json.loads(result.extracted_content)
            
            # Save with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"news_{timestamp}.json"
            
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump({
                    "scraped_at": datetime.now().isoformat(),
                    "source": result.url,
                    "count": len(articles),
                    "articles": articles
                }, f, indent=2, ensure_ascii=False)
            
            print(f"\n✓ Aggregated {len(articles)} articles")
            print(f"✓ Saved to {output_file}")
        else:
            print(f"✗ Error: {result.error_message}")


# Example 7: Session-based crawling
async def example_session_crawl():
    """Use sessions to maintain state across requests"""
    print("\n" + "=" * 60)
    print("Example 7: Session-Based Crawling")
    print("=" * 60)
    
    session_id = "my-persistent-session"
    
    urls = [
        "https://example.com",
        "https://example.org",
        "https://example.net"
    ]
    
    async with AsyncWebCrawler() as crawler:
        for i, url in enumerate(urls, 1):
            config = CrawlerRunConfig(
                session_id=session_id,  # Reuse same browser session
                cache_mode=CacheMode.BYPASS
            )
            
            result = await crawler.arun(url, config=config)
            
            if result.success:
                print(f"✓ [{i}] {url} - {result.status_code}")
            else:
                print(f"✗ [{i}] {url} - Failed")
    
    print(f"\n✓ Crawled {len(urls)} URLs with session: {session_id}")


async def main():
    """Run all advanced examples"""
    print("\n" + "="*60)
    print("CRAWL4AI ADVANCED EXAMPLES")
    print("="*60 + "\n")
    
    try:
        await example_deep_crawl()
        await example_streaming_crawl()
        await example_filtered_crawl()
        await example_documentation_scraper()
        await example_product_scraper()
        await example_news_aggregator()
        await example_session_crawl()
        
        print("\n" + "="*60)
        print("All advanced examples completed!")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"\n✗ Error running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
