import os
import pandas as pd

BASE_DIR = os.path.dirname(__file__)

words_df = pd.read_csv(os.path.join(BASE_DIR, "russian3words.csv"))
forms_df = pd.read_csv(os.path.join(BASE_DIR, "russian3words_forms.csv"))
nouns_df = pd.read_csv(os.path.join(BASE_DIR, "russian3nouns.csv"))


for df in [words_df, forms_df]:
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].astype(str).str.strip().str.lower()


def identify_word_type(word):
    """Try to identify the word type (noun, verb, adjective, etc.)."""
    word = word.strip().lower()
    row = words_df[words_df["bare"] == word]
    if not row.empty:
        return row.iloc[0]["type"]

    # fallback: find by form
    form_row = forms_df[forms_df["form_bare"] == word]
    if not form_row.empty:
        word_id = int(form_row.iloc[0]["word_id"])
        base_row = words_df[words_df["id"] == word_id]
        if not base_row.empty:
            return base_row.iloc[0]["type"]
    return None


def get_word_forms(word):
    """Return all inflected forms for a word, whether base or inflected."""
    word = word.strip().lower()

    # Try to find the base word first
    word_row = words_df[words_df["bare"] == word]

    if word_row.empty:
        # If not found, try to find it in the forms list
        form_row = forms_df[forms_df["form_bare"] == word]
        if not form_row.empty:
            word_id = int(form_row.iloc[0]["word_id"])
            word_row = words_df[words_df["id"] == word_id]

    if word_row.empty:
        return [f"Word '{word}' not found."]

    word_id = int(word_row.iloc[0]["id"])
    word_type = word_row.iloc[0]["type"]

    if word_type == "noun":
        return get_noun_forms(word_id, word)
    elif word_type == "adjective":
        return get_adjective_forms(word_id, word)
    elif word_type == "verb":
        return get_verb_forms(word_id, word)
    else:
        return [f"Unsupported word type: {word_type}"]


def get_noun_forms(word_id, base_word):
    noun_info = nouns_df[nouns_df["word_id"] == word_id]
    gender = noun_info.iloc[0]["gender"] if not noun_info.empty else "Unknown"
    number = "Plural" if not noun_info.empty and noun_info.iloc[0]["pl_only"] else "Singular"

    case_map = {
        "sg_nom": "Nominative (sg)",
        "sg_gen": "Genitive (sg)",
        "sg_dat": "Dative (sg)",
        "sg_acc": "Accusative (sg)",
        "sg_inst": "Instrumental (sg)",
        "sg_prep": "Prepositional (sg)",
        "pl_nom": "Nominative (pl)",
        "pl_gen": "Genitive (pl)",
        "pl_dat": "Dative (pl)",
        "pl_acc": "Accusative (pl)",
        "pl_inst": "Instrumental (pl)",
        "pl_prep": "Prepositional (pl)"
    }

    forms = [f"Gender - {gender}", f"Number - {number}"]
    for key, case in case_map.items():
        row = forms_df[(forms_df["word_id"] == word_id) &
                       (forms_df["form_type"].str.contains(f"noun_{key}", case=False, na=False))]
        form = row.iloc[0]["form_bare"] if not row.empty else base_word
        forms.append(f"{case} - {form}")
    return forms


def get_adjective_forms(word_id, base_word):
    gender_map = ["m", "f", "n", "pl"]
    case_map = ["nom", "gen", "dat", "acc", "inst", "prep"]

    all_forms = []
    for g in gender_map:
        forms = [f"Gender/Number - {g}"]
        for c in case_map:
            key = f"adj_{g}_{c}"
            row = forms_df[(forms_df["word_id"] == word_id) &
                           (forms_df["form_type"].str.contains(key, case=False, na=False))]
            form = row.iloc[0]["form_bare"] if not row.empty else base_word
            forms.append(f"{c} - {form}")
        all_forms.append(forms)
    return all_forms


def get_verb_forms(word_id, base_word):
    pronouns = ["я", "ты", "он/она/оно", "мы", "вы", "они"]
    form_types = [
        "ru_verb_presfut_sg1", "ru_verb_presfut_sg2", "ru_verb_presfut_sg3",
        "ru_verb_presfut_pl1", "ru_verb_presfut_pl2", "ru_verb_presfut_pl3"
    ]

    forms = []
    for pronoun, key in zip(pronouns, form_types):
        row = forms_df[(forms_df["word_id"] == word_id) &
                       (forms_df["form_type"].str.contains(key, case=False, na=False))]
        form = row.iloc[0]["form_bare"] if not row.empty else base_word
        forms.append(f"{pronoun} - {form}")

    for label, key in [
        ("он (past)", "ru_verb_past_m"),
        ("она (past)", "ru_verb_past_f"),
        ("оно (past)", "ru_verb_past_n"),
        ("они (past)", "ru_verb_past_pl"),
    ]:
        row = forms_df[(forms_df["word_id"] == word_id) &
                       (forms_df["form_type"].str.contains(key, case=False, na=False))]
        form = row.iloc[0]["form_bare"] if not row.empty else base_word
        forms.append(f"{label} - {form}")

    for label, key in [
        ("(ты) Imperative", "ru_verb_imperative_sg"),
        ("(вы) Imperative", "ru_verb_imperative_pl"),
    ]:
        row = forms_df[(forms_df["word_id"] == word_id) &
                       (forms_df["form_type"].str.contains(key, case=False, na=False))]
        form = row.iloc[0]["form_bare"] if not row.empty else base_word
        forms.append(f"{label} - {form}")

    return forms




