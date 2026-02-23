#!/usr/bin/env python3
"""
Crawl4AI Templates
Copy and customize these templates for common crawling tasks
"""

import asyncio
import json
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, BrowserConfig
from crawl4ai import JsonCssExtractionStrategy
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy


# =============================================================================
# TEMPLATE 1: Simple Page Scraper
# =============================================================================
async def template_simple_scraper():
    """
    Use this template for: Single page scraping
    Customize: URL, what to print/save
    """
    URL = "https://example.com"  # ← Change this
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(URL)
        
        if result.success:
            # Save markdown
            with open("output.md", "w") as f:
                f.write(result.markdown)
            print(f"✓ Saved to output.md ({len(result.markdown)} chars)")
        else:
            print(f"✗ Error: {result.error_message}")


# =============================================================================
# TEMPLATE 2: Product/Item List Scraper
# =============================================================================
async def template_product_scraper():
    """
    Use this template for: E-commerce, listings, catalogs
    Customize: URL, schema selectors, field names
    """
    URL = "https://example.com/products"  # ← Change this
    
    # ← Customize these selectors based on target website
    schema = {
        "name": "Products",
        "baseSelector": ".product-card",  # Container for each item
        "fields": [
            {"name": "title", "selector": "h2", "type": "text"},
            {"name": "price", "selector": ".price", "type": "text"},
            {"name": "image", "selector": "img", "type": "attribute", "attribute": "src"},
            {"name": "link", "selector": "a", "type": "attribute", "attribute": "href"}
        ]
    }
    
    strategy = JsonCssExtractionStrategy(schema)
    config = CrawlerRunConfig(extraction_strategy=strategy)
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(URL, config=config)
        
        if result.success and result.extracted_content:
            products = json.loads(result.extracted_content)
            
            # Save to JSON
            with open("products.json", "w") as f:
                json.dump(products, f, indent=2)
            
            print(f"✓ Extracted {len(products)} products")
            print(f"✓ Saved to products.json")
        else:
            print(f"✗ Error: {result.error_message}")


# =============================================================================
# TEMPLATE 3: News/Article Scraper
# =============================================================================
async def template_news_scraper():
    """
    Use this template for: News sites, blogs, article aggregation
    Customize: URL, schema selectors
    """
    URL = "https://news-site.com"  # ← Change this
    
    schema = {
        "name": "Articles",
        "baseSelector": "article, .article-item, .news-card",
        "fields": [
            {"name": "headline", "selector": "h1, h2, .title", "type": "text"},
            {"name": "summary", "selector": ".summary, .excerpt, p", "type": "text"},
            {"name": "author", "selector": ".author, .byline", "type": "text"},
            {"name": "date", "selector": "time, .date", "type": "text"},
            {"name": "url", "selector": "a", "type": "attribute", "attribute": "href"}
        ]
    }
    
    strategy = JsonCssExtractionStrategy(schema)
    config = CrawlerRunConfig(
        extraction_strategy=strategy,
        excluded_tags=["nav", "footer", "aside"]
    )
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(URL, config=config)
        
        if result.success and result.extracted_content:
            articles = json.loads(result.extracted_content)
            
            with open("articles.json", "w") as f:
                json.dump(articles, f, indent=2)
            
            print(f"✓ Scraped {len(articles)} articles")
            for i, article in enumerate(articles[:5], 1):
                print(f"{i}. {article.get('headline', 'No title')}")


# =============================================================================
# TEMPLATE 4: Multi-Page Documentation Scraper
# =============================================================================
async def template_documentation_scraper():
    """
    Use this template for: Documentation, wikis, knowledge bases
    Customize: URL, depth, page limit
    """
    START_URL = "https://docs.example.com"  # ← Change this
    MAX_DEPTH = 2  # ← How many levels deep to crawl
    MAX_PAGES = 20  # ← Maximum pages to crawl
    
    from pathlib import Path
    output_dir = Path("docs_output")
    output_dir.mkdir(exist_ok=True)
    
    deep_strategy = BFSDeepCrawlStrategy(
        max_depth=MAX_DEPTH,
        max_pages=MAX_PAGES,
        include_external=False,
        stream=True  # Process pages as they arrive
    )
    
    config = CrawlerRunConfig(
        deep_crawl_strategy=deep_strategy,
        css_selector="main, article, .content",
        excluded_tags=["nav", "footer", "aside", "script"]
    )
    
    page_count = 0
    
    async with AsyncWebCrawler() as crawler:
        async for result in crawler.arun(START_URL, config=config):
            if result.success:
                # Create filename from URL
                filename = result.url.split("/")[-1] or "index"
                safe_filename = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)
                
                # Save as markdown
                output_path = output_dir / f"{page_count:03d}_{safe_filename}.md"
                with open(output_path, "w") as f:
                    f.write(f"# {result.title}\n\n")
                    f.write(f"**URL:** {result.url}\n\n---\n\n")
                    f.write(result.markdown)
                
                page_count += 1
                print(f"✓ [{page_count}] {safe_filename}.md")
    
    print(f"\n✓ Scraped {page_count} pages to {output_dir}/")


# =============================================================================
# TEMPLATE 5: Dynamic Content (JavaScript)
# =============================================================================
async def template_javascript_scraper():
    """
    Use this template for: JavaScript-heavy sites, SPAs, lazy loading
    Customize: URL, JavaScript code, selectors
    """
    URL = "https://example.com/dynamic"  # ← Change this
    
    browser_config = BrowserConfig(
        headless=True,
        java_script_enabled=True
    )
    
    # ← Customize JavaScript based on what needs to be clicked/loaded
    js_code = """
    (async () => {
        // Click "Load More" button
        const loadMore = document.querySelector('.load-more, button.show-more');
        if (loadMore) {
            loadMore.click();
            await new Promise(resolve => setTimeout(resolve, 2000));
        }
        
        // Or scroll to bottom for infinite scroll
        window.scrollTo(0, document.body.scrollHeight);
        await new Promise(resolve => setTimeout(resolve, 2000));
    })();
    """
    
    run_config = CrawlerRunConfig(
        js_code=[js_code],
        wait_for="css:.loaded-content",  # ← Wait for this element
        page_timeout=30000
    )
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun(URL, config=run_config)
        
        if result.success:
            with open("dynamic_content.md", "w") as f:
                f.write(result.markdown)
            print(f"✓ Saved dynamic content ({len(result.markdown)} chars)")


# =============================================================================
# TEMPLATE 6: Authenticated Pages (Login Required)
# =============================================================================
async def template_authenticated_scraper():
    """
    Use this template for: Pages behind login, authenticated content
    Customize: Login URL, credentials, protected URLs
    """
    LOGIN_URL = "https://example.com/login"  # ← Change this
    USERNAME = "your-username"  # ← Change this
    PASSWORD = "your-password"  # ← Change this
    
    browser_config = BrowserConfig(headless=False)  # See login process
    session_id = "auth-session"
    
    # Login JavaScript
    login_js = f"""
    (async () => {{
        document.querySelector('#username, input[name="username"]').value = '{USERNAME}';
        document.querySelector('#password, input[name="password"]').value = '{PASSWORD}';
        document.querySelector('button[type="submit"], input[type="submit"]').click();
        await new Promise(resolve => setTimeout(resolve, 3000));
    }})();
    """
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        # Step 1: Login
        login_config = CrawlerRunConfig(
            session_id=session_id,
            js_code=[login_js]
        )
        await crawler.arun(LOGIN_URL, config=login_config)
        print("✓ Logged in")
        
        # Step 2: Crawl protected pages with same session
        protected_urls = [
            "https://example.com/dashboard",  # ← Change these
            "https://example.com/profile"
        ]
        
        for url in protected_urls:
            protected_config = CrawlerRunConfig(session_id=session_id)
            result = await crawler.arun(url, config=protected_config)
            
            if result.success:
                print(f"✓ Scraped: {url}")


# =============================================================================
# TEMPLATE 7: Batch Scraper (Multiple URLs)
# =============================================================================
async def template_batch_scraper():
    """
    Use this template for: Scraping lists of URLs in parallel
    Customize: URL list, extraction schema
    """
    URLS = [  # ← Add your URLs here
        "https://example.com/page1",
        "https://example.com/page2",
        "https://example.com/page3"
    ]
    
    # Optional: Add extraction schema
    schema = {
        "name": "Content",
        "baseSelector": "article, .content",
        "fields": [
            {"name": "title", "selector": "h1", "type": "text"},
            {"name": "text", "selector": "p", "type": "text"}
        ]
    }
    
    strategy = JsonCssExtractionStrategy(schema)
    config = CrawlerRunConfig(extraction_strategy=strategy)
    
    all_results = []
    
    async with AsyncWebCrawler() as crawler:
        results = await crawler.arun_many(URLS, config=config)
        
        for i, result in enumerate(results, 1):
            if result.success:
                print(f"✓ [{i}/{len(URLS)}] {result.url}")
                
                if result.extracted_content:
                    data = json.loads(result.extracted_content)
                    all_results.extend(data)
            else:
                print(f"✗ [{i}/{len(URLS)}] {result.url}: {result.error_message}")
    
    # Save all results
    with open("batch_results.json", "w") as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n✓ Scraped {len(results)} URLs")
    print(f"✓ Extracted {len(all_results)} items")


# =============================================================================
# TEMPLATE 8: Scheduled/Monitoring Scraper
# =============================================================================
async def template_monitoring_scraper():
    """
    Use this template for: Price monitoring, change detection, scheduled scraping
    Customize: URL, check interval, what to monitor
    """
    URL = "https://example.com/product"  # ← Change this
    CHECK_INTERVAL = 3600  # seconds (1 hour)
    
    schema = {
        "name": "Monitor",
        "baseSelector": ".product",
        "fields": [
            {"name": "price", "selector": ".price", "type": "text"},
            {"name": "stock", "selector": ".availability", "type": "text"}
        ]
    }
    
    strategy = JsonCssExtractionStrategy(schema)
    config = CrawlerRunConfig(extraction_strategy=strategy)
    
    previous_data = None
    
    while True:  # Infinite monitoring loop
        async with AsyncWebCrawler() as crawler:
            result = await crawler.arun(URL, config=config)
            
            if result.success and result.extracted_content:
                current_data = json.loads(result.extracted_content)
                
                # Check for changes
                if previous_data and current_data != previous_data:
                    print(f"🔔 CHANGE DETECTED!")
                    print(f"Previous: {previous_data}")
                    print(f"Current: {current_data}")
                    # ← Add notification logic here (email, webhook, etc.)
                
                previous_data = current_data
                print(f"✓ Checked at {asyncio.get_event_loop().time()}")
        
        # Wait before next check
        await asyncio.sleep(CHECK_INTERVAL)


# =============================================================================
# HOW TO USE THESE TEMPLATES
# =============================================================================
"""
1. Choose the template that matches your use case
2. Copy the function to a new file
3. Customize the parts marked with ← arrows
4. Run the function

Example:
    async def main():
        await template_product_scraper()
    
    if __name__ == "__main__":
        asyncio.run(main())
"""


# =============================================================================
# QUICK TEST
# =============================================================================
async def main():
    """
    Uncomment one template to test it
    """
    # await template_simple_scraper()
    # await template_product_scraper()
    # await template_news_scraper()
    # await template_documentation_scraper()
    # await template_javascript_scraper()
    # await template_authenticated_scraper()
    # await template_batch_scraper()
    # await template_monitoring_scraper()
    
    print("Select a template to run by uncommenting it in main()")


if __name__ == "__main__":
    asyncio.run(main())
