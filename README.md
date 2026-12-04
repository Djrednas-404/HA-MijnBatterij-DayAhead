# Home Assistant – Mijnbatterij.nl Koppeling

Met deze Home Assistant-configuratie bereken je het actuele en dagelijkse financiële resultaat van je thuisbatterij en stuur je deze gegevens automatisch door naar [Mijnbatterij.nl](https://mijnbatterij.nl).

## Hoe werkt de berekening?
1. **Financieel vermogen (`€/h`)**:
   * **Bij laden:** De kosten worden berekend op basis van het laadvermogen en het actuele inkooptarief.
   * **Bij ontladen:** Het ontlaadvermogen wordt opgesplitst in stroom die terug het net op gaat (berekend tegen het verkooptarief) en stroom die direct in huis wordt verbruikt (besparing berekend tegen het inkooptarief).
   * **Eigen besparing (`batterySavings`):** Telt alleen het deel van het ontladen mee dat direct eigen netafname voorkomt.
2. **Integratie & dagtotalen**:
   * Via een integratiesensor (`method: left`) worden de `€/h`-waarden omgerekend naar cumulatieve eurobedragen.
   * Een dagelijkse `utility_meter` houdt hieruit het dagresultaat en de dagbesparing bij.
3. **Verzending**:
   * Elke 5 minuten stuurt een `rest_command` de berekende bedragen, laadstatus (SoC) en dagelijkse kWh-standen als JSON naar de API van Mijnbatterij.nl.

## Installatie

### 1. API-token opslaan in `secrets.yaml`
Voeg je persoonlijke Bearer-token van Mijnbatterij.nl toe aan je `secrets.yaml` in Home Assistant:
```yaml
mijnbatterij_bearer_token: "Bearer JOUW_PERSOONLIJKE_TOKEN"
