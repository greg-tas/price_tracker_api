from scraper import extract_price_from_html


def test_extract_price_from_json_ld():
    html = """
    <html>
      <head>
        <script type="application/ld+json">
          {"@type": "Product", "offers": {"price": "49.99", "priceCurrency": "EUR"}}
        </script>
      </head>
    </html>
    """
    price, currency = extract_price_from_html(html)
    assert price == 49.99
    assert currency == "EUR"


def test_extract_price_from_meta_tag():
    html = """
    <html>
      <head>
        <meta property="product:price:amount" content="129.50" />
        <meta property="product:price:currency" content="USD" />
      </head>
    </html>
    """
    price, currency = extract_price_from_html(html)
    assert price == 129.50
    assert currency == "USD"


def test_extract_price_returns_none_when_missing():
    html = "<html><body><p>No price here</p></body></html>"
    price, currency = extract_price_from_html(html)
    assert price is None
    assert currency is None