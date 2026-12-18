import json
import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup


class ScrapeFetchError(Exception):
    pass


class PriceParseError(Exception):
    pass


def detect_currency(raw_text: str) -> Optional[str]:
    text = raw_text.upper()
    if "€" in raw_text or re.search(r"\bEUR\b", text):
        return "EUR"
    if "£" in raw_text or re.search(r"\bGBP\b", text):
        return "GBP"
    if "$" in raw_text or re.search(r"\bUSD\b", text):
        return "USD"
    return None


def parse_price_value(raw_text: str) -> Optional[float]:
    if not raw_text:
        return None
    cleaned = re.sub(r"(?<=\d)[\s\u00a0]+(?=\d)", "", raw_text).strip()
    match = re.search(r"(\d{1,6}(?:[.,]\d{1,2})?)", cleaned)
    if not match:
        return None
    number_str = match.group(1)
    if "," in number_str and "." in number_str:
        number_str = number_str.replace(".", "").replace(",", ".")
    elif "," in number_str:
        parts = number_str.split(",")
        if len(parts[1]) == 2:
            number_str = f"{parts[0].replace('.', '')}.{parts[1]}"
        else:
            number_str = number_str.replace(",", "")
    try:
        val = float(number_str)
        return val if val > 0 else None
    except ValueError:
        return None


def extract_json_ld_price(soup: BeautifulSoup) -> tuple[Optional[float], Optional[str]]:
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = script.string or script.get_text()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue

        candidates = data if isinstance(data, list) else [data]
        for entry in candidates:
            if not isinstance(entry, dict):
                continue
            offers = entry.get("offers")
            offer_list = offers if isinstance(offers, list) else [offers] if isinstance(offers, dict) else []
            for offer in offer_list:
                if not isinstance(offer, dict):
                    continue
                price_val = parse_price_value(str(offer.get("price", "")))
                if price_val is not None:
                    curr = offer.get("priceCurrency")
                    return price_val, str(curr).upper() if curr else None
    return None, None


def extract_price_from_html(html: str) -> tuple[Optional[float], Optional[str]]:
    soup = BeautifulSoup(html, "html.parser")

    meta_selectors = [
        {"property": "product:price:amount"},
        {"property": "og:price:amount"},
        {"name": "twitter:data1"},
        {"itemprop": "price"},
    ]
    for attrs in meta_selectors:
        tag = soup.find("meta", attrs=attrs)
        if tag and tag.get("content"):
            parsed = parse_price_value(tag["content"])
            if parsed is not None:
                curr_tag = soup.find("meta", attrs={"property": "product:price:currency"}) or soup.find(
                    "meta", attrs={"property": "og:price:currency"}
                )
                curr = curr_tag["content"].upper() if curr_tag and curr_tag.get("content") else detect_currency(html)
                return parsed, curr

    ld_price, ld_curr = extract_json_ld_price(soup)
    if ld_price is not None:
        return ld_price, ld_curr or detect_currency(html)

    prop_tag = soup.find(attrs={"itemprop": "price"})
    if prop_tag:
        candidate = prop_tag.get("content") or prop_tag.get_text(" ", strip=True)
        parsed = parse_price_value(candidate)
        if parsed is not None:
            return parsed, detect_currency(candidate) or detect_currency(html)

    text = soup.get_text(" ", strip=True)
    matches = re.findall(
        r"(?:€|EUR\b|£|GBP\b|\$|USD\b)\s*(\d{1,6}(?:[.,]\d{1,2})?)|(\d{1,6}(?:[.,]\d{1,2})?)\s*(?:€|EUR\b|£|GBP\b|\$|USD\b)",
        text,
        flags=re.IGNORECASE,
    )
    prices: list[float] = []
    for m1, m2 in matches:
        val = parse_price_value(m1 or m2)
        if val is not None:
            prices.append(val)

    if prices:
       return prices[0], detect_currency(text)

    return None, None


def fetch_and_extract_price(url: str) -> tuple[float, Optional[str]]:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "el-GR,el;q=0.9,en;q=0.8",
    }

    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers=headers) as client:
            response = client.get(url)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise ScrapeFetchError(f"Failed to fetch URL: {exc}") from exc

    extracted_price, detected_currency = extract_price_from_html(response.text)
    if extracted_price is None:
        raise PriceParseError("Could not detect a valid price on the page.")

    return extracted_price, detected_currency