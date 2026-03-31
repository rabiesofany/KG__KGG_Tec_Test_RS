# Auto-install requests if missing
import subprocess, sys
try:
    import requests
except ImportError:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'requests'])
    import requests

# Standard library for date handling
from datetime import datetime, date


def ask(question: str, endpoint: str = 'https://query.wikidata.org/sparql'):

    # Required by Wikidata API policy — requests without a proper User-Agent get 403 error
    headers = {
        'User-Agent': 'WikidataExplorer/1.0 (https://github.com/example; example@mail.com)',
        'Accept': 'application/json',
    }

    # Normalize the question: lowercase, strip whitespace and trailing ?
    q = question.lower().strip().rstrip('?').strip()

    # Classify the question type and extract the entity name
    if 'old' in q or 'age' in q:
        qtype = 'age'
        entity_name = q.split(' is ')[-1].strip()
    elif 'population' in q:
        qtype = 'population'
        entity_name = q.split(' of ')[-1].strip()
        # Disambiguation handleing: Resolving "new york" to the city
        if entity_name == 'new york':
            entity_name = 'new york city'
    else:
        raise ValueError(f"Cannot understand: {question}")

    # Resolve the entity name to a Wikidata QID using the search API
    search_resp = requests.get('https://www.wikidata.org/w/api.php', params={
        'action': 'wbsearchentities',
        'search': entity_name,
        'language': 'en',
        'format': 'json',
        'limit': 1,
    }, headers=headers)
    search_resp.raise_for_status()
    results = search_resp.json().get('search', [])
    if not results:
        raise ValueError(f"Entity not found: {entity_name}")
    qid = results[0]['id']

    # Build the SPARQL query: P569 = date of birth, P1082 = population
    if qtype == 'age':
        sparql_query = f'SELECT ?val WHERE {{ wd:{qid} wdt:P569 ?val . }}'
    else: #Population
        sparql_query = f'SELECT ?val WHERE {{ wd:{qid} wdt:P1082 ?val . }} LIMIT 1'

    # Execute the SPARQL query against the Wikidata Query Service
    sparql_resp = requests.get(endpoint, params={
        'query': sparql_query,
        'format': 'json',
    }, headers=headers)
    sparql_resp.raise_for_status()
    bindings = sparql_resp.json().get('results', {}).get('bindings', [])
    if not bindings:
        raise ValueError(f"No data found for {qid}")
    value = bindings[0]['val']['value']

    # Calculate the final answer from the raw SPARQL result
    if qtype == 'age':
        # Parse the date of birth and compute age, adjusting for birthday not yet passed
        dob = datetime.strptime(value.lstrip('+')[:10], '%Y-%m-%d').date()
        today = date.today()
        age = today.year - dob.year
        if (today.month, today.day) < (dob.month, dob.day):
            age -= 1
        result = str(age)
    else:
        # Population comes as a decimal string, cast to int
        result = str(int(float(value)))

    print(f"[debug] {question} → QID: {qid} | raw: {value} | answer: {result}")
    return result


if __name__ == '__main__':
    assert '63' == ask('how old is Tom Cruise')
    assert '67' == ask('what age is Madonna?')
    assert '8799728' == ask('what is the population of London')
    assert '8804190' == ask('what is the population of New York?')
    print('All assertions passed')