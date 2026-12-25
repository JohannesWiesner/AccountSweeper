# SPDX-License-Identifier: MIT
"""Migrate known pre-0.5 German CSV headers and generated values to English.

Unknown custom fields and all manual values are preserved verbatim.
"""

LEGACY_HEADERS = {'Domain-Gruppe/Absenderdomain': 'Domain Group / Sender Domain',
 'Dienst (Vorschlag)': 'Service (Suggested)',
 'Original-Absenderdomains': 'Original Sender Domains',
 'Punkte': 'Score',
 'Hinweisstärke': 'Evidence Strength',
 'Nachrichten': 'Messages',
 'Erster Kontakt': 'First Contact',
 'Letzter Kontakt': 'Last Contact',
 'Erster Registrierungs-Hinweis (Betreff)': 'First Registration Evidence (Subject)',
 'Letzter Schließungs-Hinweis (Betreff)': 'Last Closure Evidence (Subject)',
 'Statushinweis': 'Status Hint',
 'Hinweiskategorien': 'Evidence Categories',
 'Sprachen (erkannte Muster)': 'Languages (Matched Patterns)',
 'Quelldatei-Nr.': 'Source File No.',
 'Account bestätigt': 'Account Confirmed',
 'Entscheidung': 'Decision',
 'Notizen': 'Notes',
 'Absenderdomain': 'Sender Domain',
 'Domain-Gruppe': 'Domain Group',
 'JDM-Treffer': 'JDM Match',
 'JDM-Dienst (Vorschlag)': 'JDM Service (Suggested)',
 'JDM-Kandidaten': 'JDM Candidates',
 'JDM-Zuordnung': 'JDM Match Type',
 'JDM-Abgeglichene Domains': 'JDM Matched Domains',
 'JDM-Nicht zugeordnete Domains': 'JDM Unmatched Domains',
 'JDM-Löschschwierigkeit': 'JDM Deletion Difficulty',
 'JDM-Löschlink': 'JDM Deletion URL',
 'JDM-Löschanleitung': 'JDM Deletion Instructions',
 'JDM-Anleitungssprache': 'JDM Instruction Language',
 'JDM-Kontaktadresse': 'JDM Contact Email',
 'JDM-Hinweis': 'JDM Note',
 'JDM-Dateistand (lokal)': 'JDM Local File Date',
 'JDM-Snapshot-ID': 'JDM Snapshot ID',
 'Löschung beantragt am': 'Deletion Requested On',
 'Löschung bestätigt am': 'Deletion Confirmed On'}

LEGACY_CATEGORY_NAMES = {'Registrierung abgeschlossen': 'Registration completed',
 'Aktivierung/Verifikation': 'Activation/verification',
 'Passwortreset': 'Password reset',
 'Login/Sicherheit': 'Login/security',
 'Willkommen': 'Welcome',
 'Bestellung/Rechnung': 'Order/invoice',
 'Mitgliedschaft/Abo': 'Membership/subscription',
 'Datenschutz/AGB': 'Privacy/terms',
 'Newsletter': 'Newsletter',
 'Gastbestellung': 'Guest order',
 'Kontolöschung gemeldet': 'Account closure reported',
 'Löschung angefragt': 'Deletion requested'}

LEGACY_VALUES = {'Widersprüchliche Konto-/Löschhinweise – prüfen': 'Conflicting account/closure evidence — review',
 'Kontolöschung gemeldet – prüfen': 'Account closure reported — review',
 'Möglicher Löschhinweis – prüfen': 'Possible deletion evidence — review',
 'Löschanfrage erkannt – keine Bestätigung': 'Deletion request detected — not confirmed',
 'Kontohinweis – heutiger Status unbekannt': 'Account evidence — current status unknown',
 'Gastbestellung – Konto nicht belegt': 'Guest order — account not established',
 'Kein eindeutiger Kontohinweis': 'No clear account evidence',
 'Unbestätigter Kandidat': 'Unverified candidate',
 'Stark': 'Strong',
 'Mittel': 'Moderate',
 'Schwach': 'Weak',
 'Kein Hinweis': 'No evidence',
 'Gmail (Sammeldomain)': 'Gmail (shared domain)',
 'Googlemail (Sammeldomain)': 'Googlemail (shared domain)',
 'Einfach (easy)': 'Easy',
 'Mittel (medium)': 'Medium',
 'Schwierig (hard)': 'Hard',
 'Eingeschränkt (limited)': 'Limited',
 'Laut JDM praktisch unmöglich (impossible)': 'Practically impossible (per JDM)',
 'Ungültige/fehlende Domain': 'Invalid/missing domain',
 'Sammeldomain – prüfen': 'Shared domain — review',
 'Kein Treffer': 'No match',
 'Mehrdeutig – prüfen': 'Ambiguous — review',
 'Mehrere Varianten/unsichere Zuordnung': 'Multiple variants/uncertain match',
 'Exakter Domain-Treffer': 'Exact domain match',
 'Subdomain-Treffer': 'Subdomain match',
 'Teiltreffer – prüfen': 'Partial match — review',
 'Treffer': 'Match',
 'Unbekannt': 'Unknown',
 'Deutsch': 'German',
 'Standard (meist Englisch)': 'Default (typically English)',
 'Keine gültige Domain in der Eingabezeile.': 'No valid domain in the input row.',
 'Sammel-/Versanddomain erkannt; keine Identifikation darüber.': 'Shared/mail delivery domain '
                                                                 'detected; cannot identify a '
                                                                 'service from it.',
 'Nicht alle Absenderdomains konnten zugeordnet werden.': 'Not all sender domains could be '
                                                          'matched.',
 'Domain fehlt im lokalen JDM-Verzeichnis.': 'Domain not found in the local JDM directory.',
 'Kein Löschlink gewählt. Kandidaten vor einer Entscheidung manuell prüfen.': 'No deletion URL '
                                                                              'selected. Review '
                                                                              'candidates manually '
                                                                              'before making a '
                                                                              'decision.',
 'Kein gültiger HTTP(S)-Löschlink vorhanden.': 'No valid HTTP(S) deletion URL available.',
 'Link nutzt unverschlüsseltes HTTP; vor Nutzung prüfen.': 'Link uses unencrypted HTTP; verify '
                                                           'before use.',
 'Kontoexistenz nicht bestätigt; Löschinformationen vor Nutzung prüfen.': 'Account existence is '
                                                                          'not confirmed; verify '
                                                                          'deletion information '
                                                                          'before use.'}

LEGACY_FILE_STEMS = {'account_kandidaten': 'account_candidates',
 'alle_absenderdomains': 'all_sender_domains',
 'alle_domain_gruppen': 'all_domain_groups'}


def migrate_header(header):
    """Translate a known legacy header; retain user-defined column names."""
    return LEGACY_HEADERS.get(header, header)


def migrate_value(header, value):
    """Translate recognised generated values only, never manual notes or decisions."""
    if header == "Evidence Categories":
        chunks = []
        for part in value.split(" | "):
            name, sep, count = part.partition(": ")
            chunks.append(LEGACY_CATEGORY_NAMES.get(name, name) + sep + count)
        return " | ".join(chunks)
    if header in {"Evidence Strength", "Status Hint", "Service (Suggested)"}:
        return LEGACY_VALUES.get(value, value)
    return value
