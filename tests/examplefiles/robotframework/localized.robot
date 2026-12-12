Language: German

*** Einstellungen ***
Dokumentation     Tests für den Warenkorb.
Bibliothek        Collections
Ressource         gemeinsam.resource
Suite Setup       Log    Start
Task Tags         schnell

*** Settings ***
Bibliothek        String
Library           OperatingSystem
Test Timeout      1 min

*** Variablen ***
${NAME}           Anna
@{LISTE}          eins    zwei

*** Testfälle ***
Begrüßung Funktioniert
    [Dokumentation]    Prüft die Begrüßung.
    [Tags]    gruss
    Angenommen Begrüße    ${NAME}
    Dann Log    Fertig
    FOR    ${eintrag}    IN    @{LISTE}
        Log    ${eintrag}
    END

*** Schlüsselwörter ***
Begrüße
    [Dokumentation]    Gibt eine Begrüßung aus.
    [Argumente]    ${wer}
    Log    Hallo, ${wer}!
