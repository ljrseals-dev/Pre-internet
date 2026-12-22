#!/usr/bin/env python3
"""Print a quick priority list of early-internet sources for the catalog."""

SOURCES = [
    (1, "RFC Series", "https://www.rfc-editor.org/", "public_domain", "Clean technical text, 1969–"),
    (2, "Early Usenet (UTZOO+)", "search: UTZOO NetNews Archive", "unknown", "Largest pre-Web conversation corpus"),
    (3, "CERN first website", "https://info.cern.ch/", "public_domain", "Origin of the WWW"),
    (4, "SLAC first US server", "https://ahro.slac.stanford.edu/wwwslac-exhibit/early-web-chronology-and-documents-1991-1994", "unknown", "First Web server outside Europe"),
    (5, "ARPANET directories", "https://archive.org/details/digibarn-documents-arpanet-directory-1977-82-85-info", "unknown", "Host/user lists, topology"),
    (6, "Gopher archives", "search: Gopherbot 2007", "unknown", "Pre-Web distributed info system"),
]

def main():
    print("Early Internet / Pre-Web — Priority Sources\n")
    print(f"{'#':<3} {'Source':<28} {'Rights':<14} {'Notes'}")
    print("-" * 80)
    for pri, name, url, rights, notes in SOURCES:
        print(f"{pri:<3} {name:<28} {rights:<14} {notes}")
        print(f"    {url}")
    print("\nSee docs/source-inventory.md for full annotated links and metadata guidance.")

if __name__ == "__main__":
    main()
