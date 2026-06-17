#!/usr/bin/env python3
"""Fetch all 2026 World Cup matches from Wikipedia and output as JS array"""
import re, json, sys, urllib.request

GROUPS = 'ABCDEFGHIJKL'

FIFA_CODES = {
    'MEX': 'Mexico', 'RSA': 'South Africa', 'KOR': 'South Korea', 'CZE': 'Czech Republic',
    'CAN': 'Canada', 'BIH': 'Bosnia', 'IRN': 'Iran', 'ECU': 'Ecuador',
    'BRA': 'Brazil', 'MAR': 'Morocco', 'NZL': 'New Zealand', 'PAR': 'Paraguay',
    'ARG': 'Argentina', 'CHI': 'Chile', 'CMR': 'Cameroon', 'KSA': 'Saudi Arabia',
    'ENG': 'England', 'SEN': 'Senegal', 'USA': 'United States', 'GHA': 'Ghana',
    'FRA': 'France', 'UKR': 'Ukraine', 'JPN': 'Japan', 'TUN': 'Tunisia',
    'ESP': 'Spain', 'PER': 'Peru', 'AUS': 'Australia', 'CRO': 'Croatia',
    'GER': 'Germany', 'NGA': 'Nigeria', 'ITA': 'Italy', 'URU': 'Uruguay',
    'NED': 'Netherlands', 'CIV': 'Ivory Coast', 'POR': 'Portugal', 'ALG': 'Algeria',
    'BEL': 'Belgium', 'DEN': 'Denmark', 'SUI': 'Switzerland', 'EGY': 'Egypt',
    'COL': 'Colombia', 'CRC': 'Costa Rica', 'HUN': 'Hungary', 'WAL': 'Wales',
    'POL': 'Poland', 'SWE': 'Sweden', 'SRB': 'Serbia', 'TUR': 'Turkey',
    'CPV': 'Cape Verde', 'CUW': 'Curaçao', 'JOR': 'Jordan', 'UZB': 'Uzbekistan',
    'SVK': 'Slovakia', 'NOR': 'Norway', 'PAN': 'Panama', 'VEN': 'Venezuela',
    'BOL': 'Bolivia', 'SCO': 'Scotland', 'SVN': 'Slovenia', 'GRE': 'Greece',
    'ROU': 'Romania', 'TOG': 'Togo', 'IRQ': 'Iraq', 'QAT': 'Qatar',
    'OMA': 'Oman', 'CHN': 'China', 'ZAM': 'Zambia', 'MLI': 'Mali',
    'ANG': 'Angola', 'BEN': 'Benin', 'COD': 'DR Congo', 'MOZ': 'Mozambique',
    'EQG': 'Equatorial Guinea', 'SDN': 'Sudan', 'MAD': 'Madagascar', 'GUI': 'Guinea',
    'HAI': 'Haiti', 'AUT': 'Austria', 'BIH': 'Bosnia and Herzegovina',
}

def fetch_raw(title):
    url = f"https://en.wikipedia.org/w/index.php?title={title}&action=raw"
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')

def extract_nested_template(text, start_pos):
    """Extract a template starting at {{ from text, handling nested {{}}"""
    depth = 0
    i = start_pos
    result = []
    while i < len(text):
        c = text[i]
        if text[i:i+2] == '{{':
            depth += 1
            result.append('{{')
            i += 2
        elif text[i:i+2] == '}}':
            depth -= 1
            result.append('}}')
            i += 2
            if depth == 0:
                return ''.join(result), i
        else:
            result.append(c)
            i += 1
    return ''.join(result), i

def extract_matches(content):
    """Extract matches from raw wiki text using balanced template parsing"""
    matches = []
    search_start = 0
    
    while True:
        # Find next football box invocation
        idx = content.find('{{#invoke:football box|main', search_start)
        if idx < 0:
            break
        
        # Extract the full template with balanced nesting
        template, end_pos = extract_nested_template(content, idx)
        search_start = end_pos
        
        # Parse the template body
        m = {}
        body = template[len('{{#invoke:football box|main'):-2]  # Remove outer {{ }}
        
        for line in body.split('\n'):
            line = line.strip()
            if '=' in line:
                key, val = line.split('=', 1)
                key = key.strip().lstrip('|').lower()
                val = val.strip()
                
                if key == 'date':
                    d = re.search(r'\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)', val)
                    if d:
                        m['date'] = f"{d.group(1)}-{d.group(2).zfill(2)}-{d.group(3).zfill(2)}"
                    else:
                        m['date'] = val
                elif key == 'team1':
                    flag = re.search(r'\{\{#invoke:flag\|fb-rt\|(\w+)\}\}', val)
                    if flag:
                        m['team1_name'] = FIFA_CODES.get(flag.group(1), flag.group(1))
                    else:
                        # Try {{fb|...}}
                        flag2 = re.search(r'\{\{fb\|(\w+)\}\}', val)
                        if flag2:
                            m['team1_name'] = FIFA_CODES.get(flag2.group(1), flag2.group(1))
                        else:
                            m['team1_name'] = re.sub(r'\{\{.*?\}\}', '', val).strip()
                elif key == 'team2':
                    flag = re.search(r'\{\{#invoke:flag\|fb\|(\w+)\}\}', val)
                    if flag:
                        m['team2_name'] = FIFA_CODES.get(flag.group(1), flag.group(1))
                    else:
                        flag2 = re.search(r'\{\{fb-rt\|(\w+)\}\}', val)
                        if flag2:
                            m['team2_name'] = FIFA_CODES.get(flag2.group(1), flag2.group(1))
                        else:
                            m['team2_name'] = re.sub(r'\{\{.*?\}\}', '', val).strip()
                elif key == 'score':
                    s = re.search(r'\|\s*(\d+)\s*[–-]\s*(\d+)', val)
                    if s:
                        m['score_home'] = int(s.group(1))
                        m['score_away'] = int(s.group(2))
                        m['completed'] = True
                    else:
                        m['completed'] = False
        
        if 'team1_name' in m and 'team2_name' in m:
            matches.append(m)
    
    return matches

# Fetch all groups
all_matches = []
for g in GROUPS:
    print(f"Fetching Group {g}...", file=sys.stderr)
    try:
        content = fetch_raw(f"2026_FIFA_World_Cup_Group_{g}")
        matches = extract_matches(content)
        print(f"  Found {len(matches)} matches", file=sys.stderr)
        for match in matches:
            match['group'] = f"Group {g}"
        all_matches.extend(matches)
    except Exception as e:
        print(f"  Error: {e}", file=sys.stderr)

# Sort by date
all_matches.sort(key=lambda m: m.get('date', ''))

print(f"// Total matches: {len(all_matches)}", file=sys.stderr)

# Create JS array
print("const WORLD_CUP_2026_MATCHES = [")
for m in all_matches:
    home = m.get('team1_name', '?')
    away = m.get('team2_name', '?')
    score_h = m.get('score_home', 'null')
    score_a = m.get('score_away', 'null')
    completed = 'true' if m.get('completed', False) else 'false'
    date = m.get('date', '')
    group = m.get('group', '')
    
    print(f'  {{ id: genId(), group: "{group}", date: "{date}", home: "{home}", away: "{away}", resultHome: {score_h}, resultAway: {score_a}, completed: {completed}, stadium: "" }},')

print("];")
