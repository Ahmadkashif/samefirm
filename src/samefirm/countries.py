"""Country names used in the US sanctions list, as two-letter codes."""

_NAMES = """
RU Russia|IR Iran|AE United Arab Emirates|CN China|MX Mexico|HK Hong Kong|TR Turkey|LB Lebanon|KH Cambodia|IN India
MH Marshall Islands|CO Colombia|GB United Kingdom|BY Belarus|CY Cyprus|KP Korea, North|SG Singapore|DE Germany|PA Panama
SY Syria|PK Pakistan|UA Ukraine|CU Cuba|BG Bulgaria|US United States|YE Yemen|MT Malta|CA Canada|VG Virgin Islands, British
MM Burma|AF Afghanistan|ZA South Africa|CH Switzerland|VE Venezuela|NL Netherlands|MV Maldives|IQ Iraq|PE Peru|MY Malaysia
RS Serbia|CD Congo, Democratic Republic of the|TH Thailand|BE Belgium|KG Kyrgyzstan|TW Taiwan|LR Liberia|SC Seychelles
GT Guatemala|OM Oman|NI Nicaragua|FR France|ES Spain|HN Honduras|KW Kuwait|IT Italy|BA Bosnia and Herzegovina|EE Estonia
SD Sudan|LI Liechtenstein|PS Palestinian|ID Indonesia|SK Slovakia|EC Ecuador|XK Kosovo|SS South Sudan|DO Dominican Republic
GR Greece|KZ Kazakhstan|GM The Gambia|MD Moldova|VN Vietnam|PL Poland|SA Saudi Arabia|FI Finland|EG Egypt|UZ Uzbekistan
CZ Czech Republic|NG Nigeria|IL Israel|CF Central African Republic|AR Argentina|LV Latvia|BR Brazil|KY Cayman Islands
AO Angola|LU Luxembourg|RO Romania|SI Slovenia|JP Japan|BS Bahamas, The|LK Sri Lanka|IE Ireland|AT Austria|HU Hungary
SO Somalia|PY Paraguay|ZW Zimbabwe|MK North Macedonia, The Republic of|BD Bangladesh|KE Kenya|RW Rwanda|CR Costa Rica
AZ Azerbaijan|HR Croatia|DZ Algeria|UG Uganda|NZ New Zealand|JE Jersey|MZ Mozambique|BJ Benin|GI Gibraltar|AM Armenia
PH Philippines|GE Georgia|TJ Tajikistan|AU Australia|LY Libya|LA Laos|KN Saint Kitts and Nevis|JM Jamaica|SL Sierra Leone
QA Qatar|BZ Belize|PW Palau|SE Sweden|KR Korea, South|ML Mali|CI Cote d Ivoire|DJ Djibouti|SR Suriname|BB Barbados
AL Albania|JO Jordan|DK Denmark|TZ Tanzania|TN Tunisia|ME Montenegro|NA Namibia|VC Saint Vincent and the Grenadines
LT Lithuania|PT Portugal|GY Guyana|CL Chile|TM Turkmenistan|NO Norway|BH Bahrain|BF Burkina Faso|UY Uruguay|MO Macau
ZM Zambia|IM Man, Isle of|HT Haiti|PS West Bank|MN Mongolia|BO Bolivia|BM Bermuda|MU Mauritius|ER Eritrea|ET Ethiopia
GH Ghana|SV El Salvador|WS Samoa|SM San Marino|MC Monaco|AG Antigua and Barbuda|GG Guernsey|KM Comoros|CW Curacao
CG Congo, Republic of the|DM Dominica|NE Niger|GN Guinea|IS Iceland
"""
CODES = {part[3:]: part[:2] for line in _NAMES.strip().splitlines() for part in line.split("|")}


def code(name: str | None) -> str:
    """Two-letter code, or an empty string for a name we do not know."""
    name = (name or "").strip()
    return name if len(name) == 2 and name.isupper() else CODES.get(name, "")
