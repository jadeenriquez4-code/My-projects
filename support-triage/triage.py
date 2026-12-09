import re
import unicodedata

CATEGORY_RULES = {
    "Import": ("import", "importation", "csv", "roster", "staff id", "duplicate id"),
    "Login": ("login", "sign in", "locked out", "connexion", "connecter", "mot de passe"),
    "Onboarding": ("training", "formation", "onboarding", "first note", "premiere note", "invitation"),
}
HIGH_IMPACT = ("whole team", "entire team", "toute l equipe", "import is blocked",
               "importation est bloquee")
LABELS = {
    "en": {"Import": "Data import", "Login": "Login", "Onboarding": "Onboarding",
           "Review": "Needs review", "High": "High", "Normal": "Normal"},
    "fr": {"Import": "Importation de données", "Login": "Connexion", "Onboarding": "Intégration",
           "Review": "À examiner", "High": "Élevée", "Normal": "Normale"},
}
REPLIES = {
    "en": {
        "Login": "Thanks for letting us know. Could you confirm when the sign-in issue started, "
                 "how many staff are affected, and the exact error message? Please leave out passwords and codes.",
        "Onboarding": "Happy to help with a first-note walkthrough. Could you share two times that work "
                      "for your team and confirm whether everyone has accepted their invitation?",
        "Import": "Thanks for flagging the roster issue. Could you share the row numbers and error labels "
                  "from the validation report? Please leave out staff records. For dates, use YYYY-MM-DD.",
        "Review": "Thanks for reaching out. Could you tell us what you were trying to do, what happened, "
                  "and how many staff are affected?",
    },
    "fr": {
        "Login": "Bonjour, merci de nous avoir avisés. Depuis quand avez-vous ce problème de connexion? "
                 "Pouvez-vous préciser combien de personnes sont touchées et nous transmettre le message "
                 "d’erreur, sans inclure de mot de passe ni de code?",
        "Onboarding": "Bonjour, on peut vous accompagner pour la rédaction d’une première note. "
                      "Pouvez-vous nous proposer deux plages horaires et confirmer que chaque personne "
                      "a accepté son invitation?",
        "Import": "Bonjour, merci de nous avoir signalé le problème. Pouvez-vous nous transmettre les "
                  "numéros de ligne et les messages d’erreur du rapport, sans joindre les dossiers du "
                  "personnel? Pour les dates, utilisez le format AAAA-MM-JJ.",
        "Review": "Bonjour, merci de nous avoir écrit. Pouvez-vous nous préciser ce que vous tentiez "
                  "de faire, ce qui s’est passé et combien de personnes sont touchées?",
    },
}


def normalize(message):
    decomposed = unicodedata.normalize("NFKD", message.casefold())
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " " + " ".join(re.findall(r"[a-z0-9]+", plain)) + " "


def suggest(message, locale):
    normalized = normalize(message)
    category, category_match = next(
        ((category, term) for category, terms in CATEGORY_RULES.items()
         for term in terms if f" {term} " in normalized),
        ("Review", None),
    )
    impact_match = next((term for term in HIGH_IMPACT if f" {term} " in normalized), None)
    priority = "High" if impact_match else "Normal"
    return (LABELS[locale][category], LABELS[locale][priority], REPLIES[locale][category],
            category_match, impact_match)
