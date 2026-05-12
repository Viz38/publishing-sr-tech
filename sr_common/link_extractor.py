import re
import logging
from typing import List, Set
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

logger = logging.getLogger("sr_common.link_extractor")

def extract_nav_links(html: str, base_url: str, priority_paths: List[List[str]]) -> List[str]:
    """
    Extracts high-priority navigation links from header and footer regions.
    Falls back to body links if nav regions are sparse.
    """
    if not html:
        return []

    soup = BeautifulSoup(html, 'lxml')
    domain = urlparse(base_url).netloc
    
    # Identify potential navigation regions
    nav_regions = []
    
    # 1. Semantic Tags
    for tag in ['header', 'footer', 'nav']:
        found = soup.find_all(tag)
        if found:
            nav_regions.extend(found)
            
    # 2. Common Class/ID patterns
    patterns = [
        re.compile(r'nav', re.I),
        re.compile(r'menu', re.I),
        re.compile(r'header', re.I),
        re.compile(r'footer', re.I),
        re.compile(r'sidebar', re.I),
        re.compile(r'bottom', re.I),
        re.compile(r'top', re.I),
        re.compile(r'links', re.I)
    ]
    
    for pat in patterns:
        nav_regions.extend(soup.find_all(id=pat))
        nav_regions.extend(soup.find_all(class_=pat))

    def get_links_from_elements(elements) -> Set[str]:
        found_links = set()
        for element in elements:
            if not element: continue
            for a in element.find_all('a', href=True):
                href = a['href'].split('#')[0].rstrip('/')
                if not href: continue
                url = urljoin(base_url, href)
                parsed = urlparse(url)
                if parsed.netloc == domain and url != base_url:
                    # Ignore common binary/media extensions
                    if not any(url.lower().endswith(ext) for ext in ['.pdf', '.jpg', '.png', '.zip', '.mp4']):
                        found_links.add(url)
        return found_links

    # Initial extraction from semantic nav regions
    potential_links = get_links_from_elements(nav_regions)
    
    # FAIL-SAFE: If no specific nav regions found or they contain too few links,
    # scan the entire document body as a fallback.
    if not nav_regions or len(potential_links) < 3:
        logger.debug(f"Nav regions sparse or missing. Falling back to full body scan for {base_url}.")
        potential_links.update(get_links_from_elements([soup.body if soup.body else soup]))

    # Filter and Priority Matching
    selected_links = set()
    
    # Try to match the priority paths (e.g., ['about', 'company'], ['product', 'service'])
    # This logic mimics the existing logic in Type A
    for group in priority_paths:
        matched_in_group = False
        for p_keyword in group:
            if matched_in_group:
                break
            for link in potential_links:
                if p_keyword.lower() in link.lower():
                    selected_links.add(link)
                    matched_in_group = True
                    break
                    
    # Limit to top 5-10 unique links to avoid overloading
    return list(selected_links)[:10]
