from pyswip import Prolog
from collections import Counter

def main():
    prolog = Prolog()
    prolog.consult('game_kb.pl')
    game_ids = []

    while True:
        try:
            choice = int(input("\nScegliere quale funzione eseguire:\n"
                               "1) Trova un gioco in base a determinate caratteristiche (data_rilascio,genere,tempo medio)\n"
                               "2) Trova la fascia di prezzo più frequente tra i giochi selezionati\n"
                               "3) Sulla base delle preferenze dell'utente (fascia di prezzo), trovare l'editore con più giochi tra quelli selezionati.\n"
                               "4) Mostra i 3 giochi migliori per rapporto recensioni positive/negative.\n"
                               "5) Esci\n"
                               "\nInserisci un valore: "))
            if choice == 1:
                game_ids = query_game(prolog)
            elif choice == 2:
                if game_ids:
                    find_most_common_price_range(prolog, game_ids)
                else:
                    print("Esegui prima una ricerca di giochi (opzione 1).")
            elif choice == 3:
                if game_ids:
                    find_best_publisher(prolog, game_ids)
                else:
                    print("Esegui prima una ricerca di giochi (opzione 1).")
            elif choice == 4:
                if game_ids:
                    top3_by_feedback(prolog, game_ids)
                else:
                    print("Esegui prima una ricerca di giochi (opzione 1).")
            elif choice == 5:
                print("Uscita dal programma.")
                break
            else:
                print("Input non valido. Utilizzare solo 1, 2, 3 o 4")
        except ValueError:
            print("Input non valido. Inserisci un numero.")

def query_game(prolog):
    periodo = None
    genere = None
    tempo = None
    game_ids = []  #lista per salvare i giochi trovati

    while periodo is None:
        try:
            print("\nInserisci il periodo di rilascio del gioco:")
            print("1) recente\n2) tra 2000 e 2010\n3) pre 2000")
            scelta = int(input())
            if scelta == 1:
                periodo = "recente"
            elif scelta == 2:
                periodo = "tra_2000_2010"
            elif scelta == 3:
                periodo = "pre_2000"
            else:
                print("Valore non valido.")
        except ValueError:
            print("Inserisci un numero valido.")

    while genere is None:
        generi = ["action", "indie", "rpg", "strategy", "simulation", "sports", "casual"]
        print("\nScegli un genere tra:", ", ".join(generi))
        genere_input = input("Genere: ").lower()
        if genere_input in generi:
            genere = genere_input
        else:
            print("Genere non valido.")

    while tempo is None:
        print("\nQuanto tempo medio di gioco?\n1) breve\n2) medio\n3) lungo")
        try:
            t = int(input())
            if t == 1:
                tempo = "breve"
            elif t == 2:
                tempo = "media"
            elif t == 3:
                tempo = "lungo"
            else:
                print("Valore non valido.")
        except ValueError:
            print("Inserisci un numero valido.")

    query = f"gioco(ID, {periodo}, '{genere}', {tempo})."

    # Esecuzione query
    try:
        results = list(prolog.query(query))
        if not results:
            print("Nessun gioco trovato con questi filtri.")
        else:
            print("\nGiochi trovati:")
            for res in results:
                print(res["ID"])
                game_ids.append(res["ID"])
    except Exception as e:
        print(f"Errore durante la query: {e}")

    return game_ids

def find_most_common_price_range(prolog, game_ids):
    fascia_count = {}

    for game_id in game_ids:
        query = f"prezzo({game_id}, Fascia)."
        try:
            results = list(prolog.query(query))
            for res in results:
                fascia = res["Fascia"]
                if fascia in fascia_count:
                    fascia_count[fascia] += 1
                else:
                    fascia_count[fascia] = 1
        except Exception as e:
            print(f"Errore nella query per {game_id}: {e}")

    if fascia_count:
        best_fascia = max(fascia_count, key=fascia_count.get)
        print(f"\n La fascia di prezzo più comune tra i giochi trovati è: {best_fascia}")
    else:
        print("Nessuna informazione sui prezzi disponibile per i giochi trovati.")

def find_best_publisher(prolog, game_ids):
    # scegli fascia (singola) da usare nel predicato prezzo/2
    fascia_map = {1: 'economica', 2: 'media', 3: 'costosa'}
    fascia_sel = None
    while fascia_sel is None:
        try:
            v = int(input("Seleziona fascia di prezzo accettata:\n1) economica\n2) media\n3) costosa\n"))
            if v in fascia_map:
                fascia_sel = fascia_map[v]
            else:
                print("Input non valido. Usa 1, 2 o 3.")
        except ValueError:
            print("Input non valido. Inserisci un numero.")

    counts = Counter()
    details = []  # per debug: cosa è stato contato

    for gid in game_ids:
        # publisher/2
        pubs = list(prolog.query(f"publisher({gid}, P)."))
        if not pubs:
            continue
        publisher = pubs[0]["P"]

        # prezzo/2 (alias nella KB: prezzo(ID, economica|media|costosa))
        ok = list(prolog.query(f"prezzo({gid}, {fascia_sel})."))
        if ok:
            counts[publisher] += 1
            details.append((gid, publisher, fascia_sel))

    if not counts:
        print("Non è stato trovato nessun gioco da alcun editore con il prezzo selezionato.")
        # debug utile
        # prova a vedere quanto costano i giochi non passati:
        for gid in game_ids:
            res = list(prolog.query(f"game_price({gid}, C)."))
        return

    # mostra top-3 per chiarezza (gestisce pareggi)
    top = counts.most_common(3)
    print("\nEditori più frequenti nella fascia selezionata:")
    for name, cnt in top:
        print(f"- {name}: {cnt}")

    best_publisher, best_cnt = top[0]
    print(f"\nIl miglior editore consigliato è: {best_publisher}")
    print(f"Numero di giochi disponibili: {best_cnt}")

def top3_by_feedback(prolog, game_ids):
    scored = []

    for gid in game_ids:
        # prendi positivi/negativi
        resP = list(prolog.query(f"positive_ratings({gid}, P)."))
        resN = list(prolog.query(f"negative_ratings({gid}, N)."))
        if not (resP and resN):
            continue

        P = int(resP[0]['P'])
        N = int(resN[0]['N'])
        ratio = P / (N + 1)  # evita divisione per zero

        # prendi il nome
        resName = list(prolog.query(f"name({gid}, Name)."))
        name = resName[0]['Name'] if resName else gid

        scored.append((gid, name, P, N, ratio))

    if not scored:
        print("Nessun dato di recensioni disponibile per i giochi selezionati.")
        return

    # ordina per ratio decrescente e prendi i primi 3
    scored.sort(key=lambda x: x[4], reverse=True)
    top = scored[:3]

    print("\nTop 3 per rapporto recensioni positive/negative:")
    for gid, name, P, N, ratio in top:
        print(f"- {name} (ID {gid}) | +{P} / -{N} | ratio={ratio:.2f}")

    return top

if __name__ == "__main__":
    main()