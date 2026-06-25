BAROQUE_COMPOSERS = [
    "Johann Sebastian Bach",
    "Antonio Vivaldi",
    "George Frideric Handel",
    "Arcangelo Corelli",
    "Jean-Philippe Rameau",
    "Henry Purcell",
    "Alessandro Scarlatti",
    "Georg Friedrich Händel",
    "Claudio Monteverdi",
    "Girolamo Frescobaldi",
    "Giovanni Battista Pergolesi",
    "Nicola Porpora",
    "Carl Philipp Emanuel Bach",
    "Wilhelm Friedemann Bach",
    "Johann Christian Bach",
    "François Couperin",
    "Jean-Marie Leclair",
    "Giuseppe Tartini",
    "Baldassare Galuppi",
    "Christoph Willuck",
    "Johann Quantz",
    "Carl Heinrich Graun",
    "Francesco Geminiani",
    "Antonio Bianchi",
    "Pietro Locatelli",
    "Giovanni Benedetto Platti",
    "Giovanni Battista Sammartini",
    "Niccolò Jommelli",
    "Niccolò Piccinni",
    "Gian Carlo Maria Clari",
    "Giovanni Pergolesi",
    "Tomaso Albinoni",
    "Gregorio Allegri",
    "Giuseppe Torelli",
    "Evaristo Felice dall'Abaco",
    "Tomaso Giovanni Albinoni",
    "Francesco Maria Veracini",
    "Jean-Philippe Rameau",
    "Michel Corrette",
    "Joseph Bodin de Boismortier",
    "Benedetto Marcello",
    "Georg Telemann",
    "Johann Melchior Molter",
    "Pietro Torelli",
    "Pietro Antonio Cesti",
    "Barbara Strozzi",
    "Elisabeth Jacquet de la Guerre",
    "Francesca Caccini",
    "Antonia Bembo",
    "Maria Nannerl Mozart",
]

def generate_write_operations(
    num_writes: int = 50000,
    num_keys: int = 50,
) -> list[tuple[int, str]]:
    
    operations = []
    for i in range(num_writes):
        artist_id = i % num_keys
        composer_index = artist_id % len(BAROQUE_COMPOSERS)
        name = BAROQUE_COMPOSERS[composer_index]
        operations.append((artist_id, name))
    
    return operations
