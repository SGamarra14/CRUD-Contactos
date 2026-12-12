"""Países para elegir el prefijo de un teléfono, con Perú al inicio y el resto por orden alfabético.

Los nombres están escritos aquí, aunque phonenumbers los tiene, porque pedírselos carga todos sus
datos geográficos: más de 90 MB de memoria. Los prefijos sí salen de la librería. Una prueba comprueba
que no falte ningún país.
"""
import phonenumbers

PERU = "PE"

NOMBRES = {
    "PE": "Perú", "AF": "Afganistán", "AL": "Albania", "DE": "Alemania", "AD": "Andorra",
    "AO": "Angola", "AI": "Anguila", "AG": "Antigua y Barbuda", "SA": "Arabia Saudita",
    "DZ": "Argelia", "AR": "Argentina", "AM": "Armenia", "AW": "Aruba", "AU": "Australia",
    "AT": "Austria", "AZ": "Azerbaiyán", "BS": "Bahamas", "BH": "Bahráin", "BD": "Bangladesh",
    "BB": "Barbados", "BE": "Bélgica", "BZ": "Belice", "BJ": "Benín", "BM": "Bermudas",
    "BY": "Bielorrusia", "BO": "Bolivia", "BQ": "Bonaire, San Eustaquio y Saba",
    "BA": "Bosnia y Hercegovina", "BW": "Botsuana", "BR": "Brasil", "BN": "Brunéi",
    "BG": "Bulgaria", "BF": "Burkina Faso", "BI": "Burundi", "BT": "Bután", "CV": "Cabo Verde",
    "KH": "Camboya", "CM": "Camerún", "CA": "Canadá", "TD": "Chad", "CZ": "Chequia", "CL": "Chile",
    "CN": "China", "CY": "Chipre", "VA": "Ciudad del Vaticano", "CO": "Colombia", "KM": "Comores",
    "CG": "Congo", "KP": "Corea del Norte", "KR": "Corea del Sur", "CI": "Costa de Marfil",
    "CR": "Costa Rica", "HR": "Croacia", "CU": "Cuba", "CW": "Curaçao", "DK": "Dinamarca",
    "DM": "Dominica", "EC": "Ecuador", "EG": "Egipto", "SV": "El Salvador",
    "AE": "Emiratos Árabes Unidos", "ER": "Eritrea", "SK": "Eslovaquia", "SI": "Eslovenia",
    "ES": "España", "US": "Estados Unidos", "EE": "Estonia", "ET": "Etiopía", "PH": "Filipinas",
    "FI": "Finlandia", "FJ": "Fiyi", "FR": "Francia", "GA": "Gabón", "GM": "Gambia",
    "GE": "Georgia", "GH": "Ghana", "GI": "Gibraltar", "GD": "Granada", "GR": "Grecia",
    "GL": "Groenlandia", "GP": "Guadalupe", "GU": "Guam", "GT": "Guatemala",
    "GF": "Guayana Francesa", "GG": "Guernsey", "GN": "Guinea", "GQ": "Guinea Ecuatorial",
    "GW": "Guinea-Bissau", "GY": "Guyana", "HT": "Haití", "NL": "Holanda", "HN": "Honduras",
    "HK": "Hong Kong", "HU": "Hungría", "IN": "India", "ID": "Indonesia", "IR": "Irán",
    "IQ": "Iraq", "IE": "Irlanda", "CX": "Isla Christmas", "AC": "Isla de la Ascensión",
    "IM": "Isla de Man", "NF": "Isla Norfolk", "IS": "Islandia", "AX": "Islas Aland",
    "KY": "Islas Caimán", "CC": "Islas Cocos", "CK": "Islas Cook", "FO": "Islas Feroe",
    "FK": "Islas Malvinas", "MP": "Islas Marianas del Norte", "MH": "Islas Marshall",
    "SB": "Islas Salomón", "TC": "Islas Turcas y Caicos", "VI": "Islas Vírgenes Americanas",
    "VG": "Islas Vírgenes Británicas", "IL": "Israel", "IT": "Italia", "JM": "Jamaica",
    "JP": "Japón", "JE": "Jersey", "JO": "Jordania", "KZ": "Kazajstán", "KE": "Kenia",
    "KG": "Kirguizistán", "KI": "Kiribati", "XK": "Kosovo", "KW": "Kuwait", "LA": "Laos",
    "LS": "Lesoto", "LV": "Letonia", "LB": "Líbano", "LR": "Liberia", "LY": "Libia",
    "LI": "Liechtenstein", "LT": "Lituania", "LU": "Luxemburgo", "MO": "Macao", "MK": "Macedonia",
    "MG": "Madagascar", "MY": "Malasia", "MW": "Malaui", "MV": "Maldivas", "ML": "Malí",
    "MT": "Malta", "MA": "Marruecos", "MQ": "Martinica", "MU": "Mauricio", "MR": "Mauritania",
    "YT": "Mayotte", "MX": "México", "FM": "Micronesia", "MD": "Moldavia", "MC": "Mónaco",
    "MN": "Mongolia", "ME": "Montenegro", "MS": "Montserrat", "MZ": "Mozambique", "MM": "Myanmar",
    "NA": "Namibia", "NR": "Nauru", "NP": "Nepal", "NI": "Nicaragua", "NE": "Níger",
    "NG": "Nigeria", "NU": "Niue", "NO": "Noruega", "NC": "Nueva Caledonia", "NZ": "Nueva Zelanda",
    "OM": "Omán", "PW": "Palaos", "PS": "Palestina", "PA": "Panamá", "PG": "Papúa New Guinea",
    "PK": "Paquistán", "PY": "Paraguay", "PF": "Polinesia Francesa", "PL": "Polonia",
    "PT": "Portugal", "PR": "Puerto Rico", "QA": "Qatar", "GB": "Reino Unido",
    "CF": "República Centroafricana", "CD": "República Democrática del Congo",
    "DO": "República Dominicana", "RE": "Reunión", "RW": "Ruanda", "RO": "Rumania", "RU": "Rusia",
    "EH": "Sahara Occidental", "WS": "Samoa", "AS": "Samoa Americana", "BL": "San Bartolomé",
    "KN": "San Cristóbal y Nieves", "SM": "San Marino", "MF": "San Martín",
    "SX": "San Martín (región holandesa)", "PM": "San Pedro y Miquelón",
    "VC": "San Vicente y las Granadinas", "SH": "Santa Helena", "LC": "Santa Lucia",
    "ST": "Santo Tomé y Príncipe", "SN": "Senegal", "RS": "Serbia", "SC": "Seychelles",
    "SL": "Sierra Leona", "SG": "Singapur", "SY": "Siria", "SO": "Somalia", "LK": "Sri Lanka",
    "SZ": "Suazilandia", "ZA": "Sudáfrica", "SD": "Sudán", "SS": "Sudán del Sur", "SE": "Suecia",
    "CH": "Suiza", "SR": "Surinam", "SJ": "Svalbard y Jan Mayen", "TH": "Tailandia",
    "TW": "Taiwán", "TZ": "Tanzania", "TJ": "Tayikistán",
    "IO": "Territorio Británico del Océano Índico", "TL": "Timor Oriental", "TG": "Togo",
    "TK": "Tokelau", "TO": "Tonga", "TT": "Trinidad y Tobago", "TA": "Tristán de Acuña",
    "TN": "Túnez", "TM": "Turkmenistán", "TR": "Turquía", "TV": "Tuvalu", "UA": "Ucrania",
    "UG": "Uganda", "UY": "Uruguay", "UZ": "Uzbekistán", "VU": "Vanuatu", "VE": "Venezuela",
    "VN": "Vietnam", "WF": "Wallis y Futuna", "YE": "Yemen", "DJ": "Yibuti", "ZM": "Zambia",
    "ZW": "Zimbabue",
}


def prefijo(pais):
    """El código telefónico de un país: 51 para Perú. Varios comparten el mismo, como +1."""
    return phonenumbers.country_code_for_region(pais)


OPCIONES = [(pais, f"{nombre} (+{prefijo(pais)})") for pais, nombre in NOMBRES.items()]


def numero_nacional(numero):
    """Un número guardado (+51987654321) como se escribe en su país (987 654 321)."""
    return phonenumbers.format_number(
        phonenumbers.parse(numero), phonenumbers.PhoneNumberFormat.NATIONAL
    )
