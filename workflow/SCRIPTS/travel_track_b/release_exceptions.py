"""My Rome release exceptions explicitly authorized for a specific entry."""

def imperial_rome_advisory(entry):
    """Only this R2 pilot may publish as a segmented walk, not a verified full route."""
    return (entry.get('id') == 'ROUTE-0009'
            and entry.get('kind') == 'route'
            and entry.get('path') == '80-Routes/routes/Imperial-Rome.md'
            and entry.get('implementation_status') == 'implemented'
            and entry.get('maturity') == 'R2'
            and any(gap.startswith('Q4 ACCESS-01:') for gap in entry.get('gaps', [])))
