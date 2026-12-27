
data/zones.json contains five public-domain IANA time zone entries from
the Debian Linux /usr/share/zoneinfo snapshot marked 2026c in tzdata.zi.
Source https://www.iana.org/time-zones
Debian tzdata copyright file lists the database as public domain.
Each named entry stores its TZif bytes in base64 alongside a SHA-256.
To refresh, regenerate from one reviewed release using the same
encoding order, verify the zone hashes and update the file digest in
schedule.py. Review vector changes before accepting a new pin.
