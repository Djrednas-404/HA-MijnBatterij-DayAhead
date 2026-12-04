# Home Assistant – MijnBatterij.nl Day-Ahead Koppeling

Met deze repository kun je het financiële resultaat en de eigen besparing van je thuisbatterij in Home Assistant berekenen en automatisch doorsturen naar [MijnBatterij.nl](https://mijnbatterij.nl) (`mode: "day_ahead"`).

De repository biedt twee manieren om dit te gebruiken:
1. **HACS / UI-configurator (`custom_components/mijnbatterij_dayahead`):** Stel alles in via een venster in Home Assistant zonder handmatig YAML aan te passen.
2. **YAML-package (`packages/mijnbatterij.yaml`):** Voor wie liever met een los YAML-bestand werkt.

## Optie 1: Installatie via HACS en de UI-configurator

1. Voeg `https://github.com/Djrednas-404/HA-MijnBatterij-DayAhead` toe als **Custom repository** in HACS (categorie: *Integration*).
2. Installeer **MijnBatterij.nl Day-Ahead** en herstart Home Assistant.
3. Ga naar **Instellingen → Apparaten & diensten → Integratie toevoegen** en zoek op **MijnBatterij.nl Day-Ahead**.
4. Koppel je sensoren voor batterijvermogen, netvermogen, inkoopprijs, verkoopprijs, laadstatus en dagtotalen, en vul je API Bearer-token in.

## Optie 2: Installatie via YAML

1. **Packages inschakelen:** Controleer of je al een `homeassistant:`-blok in je `configuration.yaml` hebt staan. Zo ja, voeg dan alleen de `packages:`-regel daarbinnen toe. Zo niet, voeg dan dit toe:
   ```yaml
   homeassistant:
     packages: !include_dir_named packages
