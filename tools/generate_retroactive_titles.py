import json
import re

# Mapeo de mejoras quirúrgicas para los videos existentes del canal
RETROACTIVE_OPTIMIZATIONS = [
    {
        "id": "8fJd_SDDPOs",
        "current_views": "10 vistas",
        "old_title": "Cómo Palantir Predice Cada Movimiento en el Campo de Batalla 🤖",
        "new_title": "Palantir: El Software Militar que Conoce Tu Próximo Movimiento 👁️",
        "why": "Elimina 'Cómo' (suena a tutorial lento). Pasa a una afirmación de poder sobre vigilancia militar."
    },
    {
        "id": "sedlsez3uy0",
        "current_views": "1 vista",
        "old_title": "¿Cómo la CIA Espió a 120 Países en Secreto Durante 50 Años?",
        "new_title": "La Empresa Suiza que Vendió a 120 Países a la CIA 🕵️",
        "why": "Elimina la pregunta pasiva. Destaca la traición corporativa de Crypto AG."
    },
    {
        "id": "0RZ5F9bbIFQ",
        "current_views": "3 vistas",
        "old_title": "La Mayor Conspiración Automotriz de la Historia 🚗",
        "new_title": "General Motors Destruyó los Trenes para Venderte Coches 🚌",
        "why": "'Conspiración' suena vago. Nombrar a General Motors y la destrucción de trenes despierta indignación real."
    },
    {
        "id": "SzPtyNov67Y",
        "current_views": "9 vistas",
        "old_title": "El Imperio de los Estrechos: Cómo Malaca, Suez y Ormuz Controlan el Mundo 💸",
        "new_title": "Los 3 Puntos del Mar que Pueden Apagar la Economía Mundial 🚢",
        "why": "Convierte una lección de geografía en una amenaza latente a la economía global."
    },
    {
        "id": "r3qHU_OTUUc",
        "current_views": "24 vistas",
        "old_title": "El Misterio de Satoshi Nakamoto y sus $70.000M 🤫",
        "new_title": "El Hombre Fantasma con $70.000 Millones en Bitcoin 🪙",
        "why": "Enfoca la figura mítica del creador de Bitcoin y la fortuna intacta."
    },
    {
        "id": "iP_Jzqnvwg0",
        "current_views": "22 vistas",
        "old_title": "¿Por Qué DuPont Ocultó la Fórmula del Teflón? 🤫",
        "new_title": "DuPont Ocultó este Químico en el 99% de los Humanos 🧪",
        "why": "Cambia la pregunta por el impacto directo en la salud de quien lee el título."
    },
    {
        "id": "uJGARiUsnoA",
        "current_views": "77 vistas",
        "old_title": "Thomas Midgley y la Mentira del Plomo en el Aire 🤯",
        "new_title": "El Químico que Envenenó a Millones por Dinero ⚠️",
        "why": "Nadie conoce a Thomas Midgley por nombre en 0.5s. 'El Químico que Envenenó a Millones' es shock puro."
    },
    {
        "id": "0X3jeYwA1no",
        "current_views": "253 vistas",
        "old_title": "La Zanja de 80km Que Mueve el 5% del Comercio Mundial 💰",
        "new_title": "El Canal de Panamá: El Peaje de $400.000 por Cruzar 🚢",
        "why": "Agrega la cifra real de cruce ($400.000 por barco) para activar el sesgo de dinero."
    },
    {
        "id": "_As9it4qpvg",
        "current_views": "9 vistas",
        "old_title": "Los Archivos Quemados de MKUltra: El Secreto de la CIA 🧠",
        "new_title": "La CIA Borró Todo: El Experimento Mental que se les Escapó 📂",
        "why": "Pone la acción de encubrimiento en primer plano ('Borró Todo')."
    },
    {
        "id": "OQCBvkFJT5s",
        "current_views": "4 vistas",
        "old_title": "¿Cómo Robaron $6,400 Millones a Binance en Minutos? 💥",
        "new_title": "El Golpe de $6.400M que Casi Quiebra a Binance en Minutos 💥",
        "why": "Afirmación directa con alta urgencia dramática."
    },
    {
        "id": "comdBDy51_U",
        "current_views": "102 vistas",
        "old_title": "El Día Que Espías vaciaron la Turbina Eólica de Enercon 🌪️",
        "new_title": "Espías del Gobierno Robaron los Planos de esta Turbina 🌪️",
        "why": "Enercon no es conocida por el gran público; el espionaje industrial sí."
    },
    {
        "id": "rPseOiqnmiY",
        "current_views": "2 vistas",
        "old_title": "¿Por Qué Las Bombillas Duran Poco? El Secreto de 1925 ⚡",
        "new_title": "El Cártel de las Bombillas: La Mentira de la Obsolescencia 💡",
        "why": "Elimina '1925' (suena viejo) y ataca la rabia de que las bombillas se fundan a propósito."
    },
    {
        "id": "RpkZjLsZL0k",
        "current_views": "39 vistas",
        "old_title": "¿Por Qué Nadie Ha Descifrado el Misterio de Cicada 3301? 🧩  #shorts #Misterio #Internet #Enigma",
        "new_title": "Cicada 3301: El Enigma Militar que Nadie Pudo Resolver 🧩",
        "why": "Elimina los hashtags pegados al título (se ven descuidados) y afirma la dificultad del enigma."
    },
    {
        "id": "J_E77ELLpqs",
        "current_views": "64 vistas",
        "old_title": "el golpe de $100M al Centro de Diamantes de Amberes 💎",
        "new_title": "Vaciaron la Bóveda Más Segura del Mundo: El Golpe de $100M 💎",
        "why": "Mayúscula inicial y gancho de 'La Bóveda Más Segura'."
    },
    {
        "id": "QN8Dl1TF2EM",
        "current_views": "3 vistas",
        "old_title": "La Habitación 39: El Sótano Secreto de Corea del Norte 💵",
        "new_title": "La Oficina 39: El Banco Secreto que Imprime Superdólares 💵",
        "why": "Evita 'Corea del Norte' (que restringe el seed pool) y destaca los dólares indetectables."
    },
    {
        "id": "huj6P0PFK3o",
        "current_views": "43 vistas",
        "old_title": "¿Cómo un error ortográfico salvó $850M de un hackeo? 🤯",
        "new_title": "Una Falta de Ortografía Salvó $850 Millones de un Golpe Digital 🏦",
        "why": "Elimina la pregunta y usa 'Golpe Digital' en vez de la palabra censurada 'hackeo'."
    },
    {
        "id": "gqsPgyKtESk",
        "current_views": "14 vistas",
        "old_title": "¿Por qué Costco NO sube el precio de su Hot Dog? 🌭",
        "new_title": "Costco Amenazó de Muerte por Subir su Hot Dog a $1.50 🌭",
        "why": "Cita la frase legendaria del fundador de Costco ('Si subes el precio, te mato'). Provoca clics masivos."
    },
    {
        "id": "mckwPGZGljw",
        "current_views": "19 vistas",
        "old_title": "¿Por qué Twitter mató a su mayor éxito? 💀",
        "new_title": "Twitter Pagó $30M por Vine Solo Para Destruirlo 📉",
        "why": "Nombra a Vine explícitamente y elimina el emoji 💀 que penaliza el algoritmo."
    },
    {
        "id": "TPb_ri0wUv8",
        "current_views": "39 vistas",
        "old_title": "El plan de Tavares que está destruyendo Stellantis 💸",
        "new_title": "El CEO que Está Hundiendo a Jeep, Fiat y Peugeot 🚗",
        "why": "Nadie busca Stellantis o Tavares; todos conocen Jeep, Fiat y Peugeot."
    },
    {
        "id": "0j-Mcqx3USU",
        "current_views": "96 vistas",
        "old_title": "¿Por qué Spotify paga tan poco a los artistas? 🚫",
        "new_title": "Spotify Gana Millones pero Paga $0.003 por Canción 🎧",
        "why": "Cifra hiper-específica ($0.003) despierta curiosidad y debate en comentarios."
    },
    {
        "id": "9Uotd-oyudI",
        "current_views": "3 vistas",
        "old_title": "¿Es SpaceX el monopolio más peligroso del mundo? 🌌",
        "new_title": "Elon Musk y SpaceX Acaban de Monopolizar el Espacio 🚀",
        "why": "Elimina la duda; afirma el monopolio de Elon Musk."
    },
    {
        "id": "6qClF4IQF-k",
        "current_views": "17 vistas",
        "old_title": "La Trampa de Nestlé Para Cobrarte Por Vivir 💀",
        "new_title": "Nestlé Privatizó el Agua y la Vende con 4.000% de Margen 💧",
        "why": "Muestra el porcentaje absurdo de ganancia en el agua embotellada."
    },
    {
        "id": "xbs24HVOto4",
        "current_views": "4 vistas",
        "old_title": "El pacto secreto entre Google y Apple al descubierto 🔍",
        "new_title": "Google Paga $20.000M al Año a Apple por Este Botón 📱",
        "why": "Cifra colosal ($20.000M) y el misterio del botón de búsqueda predeterminado."
    },
    {
        "id": "M7qk6Fl0frw",
        "current_views": "16 vistas",
        "old_title": "La GENIAL Estafa de IKEA Para Que TRABAJES Gratis 🛋️",
        "new_title": "IKEA Te Hace Montar Muebles Gratis y te Convence de que Ahorras 🛋️",
        "why": "El sesgo psicológico del Efecto IKEA explicado como afirmación directa."
    },
    {
        "id": "7ipf8wXLR8k",
        "current_views": "244 vistas",
        "old_title": "¿Por Qué NADIE Puede Vencer a Starbucks? 🚫",
        "new_title": "Starbucks No Vende Café: Vende un Monopolio Inmobiliario ☕",
        "why": "La revelación de negocio detrás de la ubicación de cada esquina."
    },
    {
        "id": "s6cXn6DCsxw",
        "current_views": "90 vistas",
        "old_title": "¿Por Qué NADIE Confía en Johnson & Johnson? 🚫",
        "new_title": "El Polvo de Talco de Johnson & Johnson que Ocultó un Escándalo ⚠️",
        "why": "Apunta al producto exacto del juicio multimillonario."
    }
]

print(f"Total optimizaciones listas: {len(RETROACTIVE_OPTIMIZATIONS)}")
for ro in RETROACTIVE_OPTIMIZATIONS:
    print(f"\n[{ro['current_views']}] ID: {ro['id']}")
    print(f"❌ ANTES: {ro['old_title']}")
    print(f"✅ AHORA: {ro['new_title']}")
