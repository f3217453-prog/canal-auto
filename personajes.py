"""100 personajes muy famosos para los videos largos. (titulo en Wikipedia en ingles, vivo?, area).
vivo=True aplica reglas MAS estrictas: sin vida privada, juicios, salud ni polemicas (ver biografias_largo.py)."""
P = [
    # --- deporte ---
    ("Lionel Messi", True, "sports"), ("Cristiano Ronaldo", True, "sports"), ("Pelé", False, "sports"),
    ("Diego Maradona", False, "sports"), ("Neymar", True, "sports"), ("Kylian Mbappé", True, "sports"),
    ("Zinedine Zidane", True, "sports"), ("Ronaldo (Brazilian footballer)", True, "sports"),
    ("Johan Cruyff", False, "sports"), ("Michael Jordan", True, "sports"), ("LeBron James", True, "sports"),
    ("Kobe Bryant", False, "sports"), ("Stephen Curry", True, "sports"), ("Muhammad Ali", False, "sports"),
    ("Mike Tyson", True, "sports"), ("Usain Bolt", True, "sports"), ("Michael Phelps", True, "sports"),
    ("Serena Williams", True, "sports"), ("Roger Federer", True, "sports"), ("Rafael Nadal", True, "sports"),
    ("Novak Djokovic", True, "sports"), ("Tiger Woods", True, "sports"), ("Lewis Hamilton", True, "sports"),
    ("Ayrton Senna", False, "sports"), ("Michael Schumacher", True, "sports"), ("Tom Brady", True, "sports"),
    ("Simone Biles", True, "sports"), ("Bruce Lee", False, "sports"), ("Babe Ruth", False, "sports"),
    ("Jesse Owens", False, "sports"),
    # --- negocios y tecnologia ---
    ("Steve Jobs", False, "business"), ("Elon Musk", True, "business"), ("Bill Gates", True, "business"),
    ("Jeff Bezos", True, "business"), ("Mark Zuckerberg", True, "business"), ("Warren Buffett", True, "business"),
    ("Henry Ford", False, "business"), ("Walt Disney", False, "business"), ("Thomas Edison", False, "business"),
    ("Nikola Tesla", False, "science"), ("Larry Page", True, "business"), ("Jack Ma", True, "business"),
    ("Coco Chanel", False, "business"), ("Oprah Winfrey", True, "business"), ("Howard Hughes", False, "business"),
    # --- ciencia ---
    ("Albert Einstein", False, "science"), ("Marie Curie", False, "science"), ("Isaac Newton", False, "science"),
    ("Stephen Hawking", False, "science"), ("Charles Darwin", False, "science"), ("Galileo Galilei", False, "science"),
    ("Leonardo da Vinci", False, "arts"), ("Alan Turing", False, "science"), ("Ada Lovelace", False, "science"),
    ("Louis Pasteur", False, "science"), ("Alexander Fleming", False, "science"), ("Carl Sagan", False, "science"),
    # --- lideres e historia ---
    ("Napoleon", False, "history"), ("Cleopatra", False, "history"), ("Julius Caesar", False, "history"),
    ("Alexander the Great", False, "history"), ("Genghis Khan", False, "history"), ("Abraham Lincoln", False, "history"),
    ("Nelson Mandela", False, "history"), ("Mahatma Gandhi", False, "history"), ("Martin Luther King Jr.", False, "history"),
    ("Winston Churchill", False, "history"), ("George Washington", False, "history"), ("Queen Victoria", False, "history"),
    ("Joan of Arc", False, "history"), ("Che Guevara", False, "history"), ("Simón Bolívar", False, "history"),
    ("Frida Kahlo", False, "arts"), ("Mother Teresa", False, "history"), ("Rosa Parks", False, "history"),
    ("Amelia Earhart", False, "history"), ("Christopher Columbus", False, "history"),
    # --- musica, cine y arte ---
    ("Michael Jackson", False, "music"), ("Elvis Presley", False, "music"), ("John Lennon", False, "music"),
    ("Freddie Mercury", False, "music"), ("Bob Marley", False, "music"), ("Taylor Swift", True, "music"),
    ("Beyoncé", True, "music"), ("Shakira", True, "music"), ("Bad Bunny", True, "music"),
    ("Madonna", True, "music"), ("Eminem", True, "music"), ("Jay-Z", True, "music"),
    ("Ludwig van Beethoven", False, "music"), ("Wolfgang Amadeus Mozart", False, "music"),
    ("Charlie Chaplin", False, "arts"), ("Marilyn Monroe", False, "arts"), ("Pablo Picasso", False, "arts"),
    ("Vincent van Gogh", False, "arts"), ("Salvador Dalí", False, "arts"), ("Audrey Hepburn", False, "arts"),
    # --- creadores ---
    ("MrBeast", True, "creators"), ("PewDiePie", True, "creators"), ("Dwayne Johnson", True, "creators"),
]
