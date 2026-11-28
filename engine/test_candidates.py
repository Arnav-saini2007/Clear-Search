from scrapers import generate_handle_candidates

test_names = [
    'Arvind Saini',
    'John Doe',
    'Alice',
    'Bob Smith Jones'
]

for name in test_names:
    candidates = generate_handle_candidates(name)
    print(f'{name}: {candidates}')