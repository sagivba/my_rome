"""My Rome release exceptions explicitly authorized for a specific entry."""

def imperial_rome_advisory(entry):
    """Only this R2 pilot may publish as a segmented walk, not a verified full route."""
    return (entry.get('id') == 'ROUTE-0009'
            and entry.get('kind') == 'route'
            and entry.get('path') == '80-Routes/routes/Imperial-Rome.md'
            and entry.get('implementation_status') == 'implemented'
            and entry.get('maturity') == 'R2'
            and any(gap.startswith('Q4 ACCESS-01:') for gap in entry.get('gaps', [])))


def central_rome_squares_advisory(entry):
    """Owner-approved publication of the two separate portions only."""
    return (entry.get('id') == 'ROUTE-0021'
            and entry.get('kind') == 'route'
            and entry.get('path') == '80-Routes/routes/Central-Rome-Squares.md'
            and entry.get('implementation_status') == 'implemented'
            and entry.get('maturity') == 'R2'
            and any('Corso del Rinascimento' in gap for gap in entry.get('gaps', [])))


def trastevere_city_guide(entry):
    """Allow the reviewed visitor guide, not the underlying continuous itinerary."""
    return (entry.get('id') == 'ROUTE-0010'
            and entry.get('kind') == 'route'
            and entry.get('path') == '80-Routes/routes/Trastevere-Jewish-Quarter.md'
            and entry.get('implementation_status') == 'implemented'
            and entry.get('maturity') == 'R2'
            and bool(entry.get('gaps')))


def vatican_city_guide(entry):
    """Allow only the reviewed ROUTE-0014 guide; do not verify continuous walking."""
    return (entry.get('id') == 'ROUTE-0014'
            and entry.get('kind') == 'route'
            and entry.get('path') == '80-Routes/routes/Vatican-Castel-Sant-Angelo.md'
            and entry.get('implementation_status') == 'implemented'
            and entry.get('maturity') == 'R2'
            and any(gap.startswith('Q4 PIAZZA-PIA:') for gap in entry.get('gaps', [])))


def trevi_city_guide(entry):
    """Owner-approved station-only R02 guide, not a verified R2/R3 walk."""
    return (entry.get('id') == 'ROUTE-0022'
            and entry.get('kind') == 'route'
            and entry.get('path') == '80-Routes/routes/Trevi-Spanish-Steps.md'
            and entry.get('implementation_status') == 'implemented'
            and entry.get('maturity') == 'R1'
            and any(gap.startswith('Q4 NAZARENO:') for gap in entry.get('gaps', [])))



def caracalla_city_guide(entry):
    """Owner-approved R06 station map with one reviewed walking link, not continuous navigation."""
    return (entry.get('id') == 'ROUTE-0023'
            and entry.get('kind') == 'route'
            and entry.get('path') == '80-Routes/routes/Circus-Maximus-Caracalla.md'
            and entry.get('implementation_status') == 'implemented'
            and entry.get('maturity') == 'R1'
            and any(gap.startswith('Q4 CARACALLA:') for gap in entry.get('gaps', [])))


def borghese_city_guide(entry):
    """Owner-approved R07 visitor guide only; no continuous walking approval."""
    return (entry.get('id') == 'ROUTE-0024'
            and entry.get('kind') == 'route'
            and entry.get('path') == '80-Routes/routes/Villa-Borghese-Art-and-Nature.md'
            and entry.get('implementation_status') == 'implemented'
            and entry.get('maturity') == 'R1'
            and any(gap.startswith('Q4 ARANCIERA:') for gap in entry.get('gaps', [])))


def testaccio_city_guide(entry):
    """Proposed R05 visitor guide only; never a continuous walking approval."""
    return (entry.get('id') == 'ROUTE-0025'
            and entry.get('kind') == 'route'
            and entry.get('path') == '80-Routes/routes/Testaccio-Aventine.md'
            and entry.get('implementation_status') == 'implemented'
            and entry.get('maturity') == 'R1'
            and any(gap.startswith('Q4 TESTACCIO:') for gap in entry.get('gaps', [])))


def segmented_advisory(entry):
    """Do not waive normal route gates for any other catalog item."""
    if imperial_rome_advisory(entry):
        return 'metro-c'
    if central_rome_squares_advisory(entry):
        return 'corso-rinascimento'
    if trastevere_city_guide(entry):
        return 'city-guide'
    if vatican_city_guide(entry):
        return 'vatican-city-guide'
    if trevi_city_guide(entry):
        return 'trevi-city-guide'
    if caracalla_city_guide(entry):
        return 'caracalla-city-guide'
    if borghese_city_guide(entry):
        return 'borghese-city-guide'
    if testaccio_city_guide(entry):
        return 'testaccio-city-guide'
    return None
