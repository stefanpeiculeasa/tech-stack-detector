import csv

FILE_NAME = "results.csv"

def count_technologies(csv_content):
    tech_counter = {}
    
    reader = csv.DictReader(csv_content.splitlines())
    
    for row in reader:
        technologies = row.get('technologies', '').strip()
        if technologies:
            techs = [t.strip() for t in technologies.split(',')]
            for tech in techs:
                if tech in tech_counter:
                    tech_counter[tech] += 1
                else:
                    tech_counter[tech] = 1
    
    return tech_counter

def main():
    with open(FILE_NAME, 'r', encoding='utf-8') as f:
        content = f.read()
    
    tech_counter = count_technologies(content)
    
    print(f"\nunique techs found: {len(tech_counter)}")

if __name__ == "__main__":
    main()