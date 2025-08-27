import pandas as pd
import re

def clean_string(s):
    """Pulisce e normalizza una stringa per l'uso in Prolog."""
    return str(s).replace("'", "").replace("\\", "").encode('ascii', 'ignore').decode()

def split_multi(val):
    """Splitta campi multi-valore in una lista pulita e minuscola."""
    parts = re.split(r'[;|,/]+', str(val))  # separatori comuni ; | , /
    return [p.strip().lower() for p in parts if p.strip()]

class KnowledgeBase:
    def createKnowledgeBase(self):
        df = pd.read_csv('../dataset/pre-processato/steam_renamed_dataset.csv')

        # Pulizia delle stringhe
        cols_to_clean = ['title', 'genre', 'publisher', 'categories']
        for c in cols_to_clean:
            if c in df.columns:
                df[c] = df[c].apply(clean_string)

        # Creazione file Prolog
        with open('game_kb.pl', 'w', encoding='utf-8') as f:
            f.write(":- discontiguous name/2.\n")
            f.write(":- discontiguous genre/2.\n")
            f.write(":- discontiguous release_year/2.\n")
            f.write(":- discontiguous publisher/2.\n")
            f.write(":- discontiguous categories/2.\n")
            f.write(":- discontiguous achievements/2.\n")
            f.write(":- discontiguous positive_ratings/2.\n")
            f.write(":- discontiguous negative_ratings/2.\n")
            f.write(":- discontiguous avg_playtime/2.\n")
            f.write(":- discontiguous game_price/2.\n\n")

            # --------- FATTI ---------
            for index, row in df.iterrows():
                gid = f"game{index + 1}"

                f.write(f"name({gid}, '{row['title']}').\n")
                # GENRE: un fatto per ciascun genere
                for g in split_multi(row.get('genre', '')):
                    f.write(f"genre({gid}, '{g}').\n")

                # Estrazione dell'anno da release_date (es: '2000-11-01' → 2000)
                if pd.notna(row['release_date']):
                    year_str = str(row['release_date'])[:4]  # prendo i primi 4 caratteri
                    if year_str.isdigit():
                        f.write(f"release_year({gid}, {int(year_str)}).\n")

                f.write(f"publisher({gid}, '{row['publisher']}').\n")
                # CATEGORIES: un fatto per ciascuna categoria
                for c in split_multi(row.get('categories', '')):
                    f.write(f"categories({gid}, '{c}').\n")

                f.write(f"achievements({gid}, {row['achievements']}).\n")
                f.write(f"positive_ratings({gid}, {int(row['positive_ratings'])}).\n")
                f.write(f"negative_ratings({gid}, {int(row['negative_ratings'])}).\n")
                f.write(f"avg_playtime({gid}, {int(row['avg_playtime'])}).\n")
                f.write(f"game_price({gid}, {float(row['game_price'])}).\n")

            # --------- REGOLE  ---------
            f.write("\n% ===================== REGOLE =====================\n")

            # Prezzo
            f.write("prezzo_economy(ID) :- game_price(ID, Cost), Cost < 9.99.\n")
            f.write("prezzo_medio(ID) :- game_price(ID, Cost), Cost >= 9.99, Cost =< 39.99.\n")
            f.write("prezzo_costoso(ID) :- game_price(ID, Cost), Cost > 39.99.\n")

            f.write("prezzo(ID, economica) :- prezzo_economy(ID).\n")
            f.write("prezzo(ID, media)     :- prezzo_medio(ID).\n")
            f.write("prezzo(ID, costosa)   :- prezzo_costoso(ID).\n")

            # Anno di uscita
            f.write("game_recente(ID) :- release_year(ID, Uscita), Uscita > 2010.\n")
            f.write("game_tra_2000_2010(ID) :- release_year(ID, Uscita), 2000 =< Uscita, Uscita =< 2010.\n")
            f.write("game_pre_2000(ID) :- release_year(ID, Uscita), Uscita < 2000.\n")

            # Genere principale
            f.write("game_genre(ID, Genre) :- genre(ID, Genre).\n")

            # Durata del gioco
            f.write("game_breve_durata(ID) :- avg_playtime(ID, Durata), Durata =< 120.\n")
            f.write("game_media_durata(ID) :- avg_playtime(ID, Durata), 120 < Durata, Durata =< 600.\n")
            f.write("game_lunga_durata(ID) :- avg_playtime(ID, Durata), Durata > 600.\n")

            # Combinazioni di anno, genere e durata
            f.write("recente_genre_durata(ID, Genre, DurataCat) :- recente_genre(ID, Genre), game_durata(ID, DurataCat).\n")
            f.write("tra_2000_2010_genre_durata(ID, Genre, DurataCat) :- tra_2000_2010_genre(ID, Genre), game_durata(ID, DurataCat).\n")
            f.write("pre_2000_genre_durata(ID, Genre, DurataCat) :- pre_2000_genre(ID, Genre), game_durata(ID, DurataCat).\n")

            # Rapporto feedback
            f.write("feedback_ratio(ID, R) :-\n")
            f.write("positive_ratings(ID, P),\n")
            f.write("negative_ratings(ID, N),\n")
            f.write("R is P / (N + 1).\n")

            # Categoria del gioco
            f.write("is_singleplayer(ID) :- categories(ID, 'single-player').\n")
            f.write("is_multiplayer(ID) :- categories(ID, 'multi-player').\n")
            f.write("is_coop(ID) :- categories(ID, 'co-op').\n")
            f.write("is_online(ID) :- categories(ID, 'online').\n")

            # Utilizzo di game_durata per categorie
            f.write("game_durata(ID, breve) :- game_breve_durata(ID).\n")
            f.write("game_durata(ID, media) :- game_media_durata(ID).\n")
            f.write("game_durata(ID, lunga) :- game_lunga_durata(ID).\n")

            # Combinazioni di anno e genere
            f.write("recente_genre(ID, Genre) :- game_recente(ID), game_genre(ID, Genre).\n")
            f.write("tra_2000_2010_genre(ID, Genre) :- game_tra_2000_2010(ID), game_genre(ID, Genre).\n")
            f.write("pre_2000_genre(ID, Genre) :- game_pre_2000(ID), game_genre(ID, Genre).\n")

            # Predicato di comodo per query
            f.write("\n% Predicato helper per query\n")
            f.write("gioco(ID, recente, Genre, Durata) :- recente_genre_durata(ID, Genre, Durata).\n")
            f.write("gioco(ID, tra_2000_2010, Genre, Durata) :- tra_2000_2010_genre_durata(ID, Genre, Durata).\n")
            f.write("gioco(ID, pre_2000, Genre, Durata) :- pre_2000_genre_durata(ID, Genre, Durata).\n")

            # Combinazioni per ogni genere
            genres = ['action', 'indie','rpg','strategy', 'simulation', 'sports', 'casual',
                      'adventure', 'education', 'racing', 'puzzle']
            for genre in genres:
                f.write(f"recente_{genre}_breve(ID) :- recente_genre_durata(ID, '{genre}', breve).\n")
                f.write(f"recente_{genre}_media(ID) :- recente_genre_durata(ID, '{genre}', media).\n")
                f.write(f"recente_{genre}_lunga(ID) :- recente_genre_durata(ID, '{genre}', lunga).\n")
                f.write(f"tra_2000_2010_{genre}_breve(ID) :- tra_2000_2010_genre_durata(ID, '{genre}', breve).\n")
                f.write(f"tra_2000_2010_{genre}_media(ID) :- tra_2000_2010_genre_durata(ID, '{genre}', media).\n")
                f.write(f"tra_2000_2010_{genre}_lunga(ID) :- tra_2000_2010_genre_durata(ID, '{genre}', lunga).\n")
                f.write(f"pre_2000_{genre}_breve(ID) :- pre_2000_genre_durata(ID, '{genre}', breve).\n")
                f.write(f"pre_2000_{genre}_media(ID) :- pre_2000_genre_durata(ID, '{genre}', media).\n")
                f.write(f"pre_2000_{genre}_lunga(ID) :- pre_2000_genre_durata(ID, '{genre}', lunga).\n")

# Crea la KB
if __name__ == '__main__':
    kb = KnowledgeBase()
    kb.createKnowledgeBase()
