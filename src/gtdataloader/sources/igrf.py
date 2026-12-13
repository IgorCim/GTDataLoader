"""Exact-generation official IGRF sources; never select an implicit latest."""

URLS = {
    generation: f"https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf{generation}coeffs.txt"
    for generation in (13, 14)
}
PUBLICATION = "https://www.ncei.noaa.gov/products/international-geomagnetic-reference-field"
