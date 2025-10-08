import requests

API_KEY = "your_yandex_api_key_here"
API_URL = "https://translate.yandex.net/api/v1.5/tr.json/translate"

def get_word_forms(word):
    
    url = API_URL
    params = {
        'key': API_KEY,
        'text': word,
        'lang': 'ru-en'
    }

    
    response = requests.get(url, params=params)

    if response.status_code == 200:
        data = response.json()
        if "text" in data:
            translated_word = data["text"][0]
            
            print(f"Original Word: {word}")
            print(f"Translated Word: {translated_word}")

            
            return {
                "nomn": translated_word,
                "gent": translated_word,  
                "datv": translated_word,  
                "accs": translated_word,  
                "ablt": translated_word,  
                "loct": translated_word, 
                "plur": translated_word,  
                "verb": None  
            }
        else:
            return {"error": "Translation or analysis failed."}
    else:
        return {"error": f"Request failed with status {response.status_code}"}

def main():
    word = input("Enter a Russian word: ").strip()
    forms = get_word_forms(word)
    
    if 'error' in forms:
        print(f"Error: {forms['error']}")
    else:
        print("Word Forms:")
        print(f"Nomn: {forms['nomn']}")
        print(f"Gen: {forms['gent']}")
        print(f"Datv: {forms['datv']}")
        print(f"Accs: {forms['accs']}")
        print(f"Ablt: {forms['ablt']}")
        print(f"Loct: {forms['loct']}")
        print(f"Plur: {forms['plur']}")
        if forms["verb"]:
            print(f"Verb Forms: {forms['verb']}")

if __name__ == "__main__":
    main()
