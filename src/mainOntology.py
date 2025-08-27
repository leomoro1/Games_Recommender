from owlready2 import *
from rdflib import RDFS, OWL
import os

def main_ontology():
    print("\nBENVENUTO NELL'ONTOLOGIA DEI VIDEOGIOCHI")
    ontology_path = 'Ontologia.owx'

    onto_path.append(os.getcwd())
    try:
        ontology = get_ontology(ontology_path).load()
    except Exception as e:
        print(f"Errore nel caricamento dell'ontologia '{ontology_path}': {e}")
        return

    def _first_or_none(lst):
        return lst[0] if lst else None

    def is_top_level_asserted(cls: ThingClass) -> bool:
        g = default_world.as_rdflib_graph()
        cls_iri = default_world._unabbreviate(cls.storid)  # RDF URIRef
        for _, _, o in g.triples((cls_iri, RDFS.subClassOf, None)):
            if o != OWL.Thing:
                return False
        return True

    def is_top_level_reasoned(cls: ThingClass) -> bool:
        #TRUE se, considerando le inferenze, la classe non ha superclassi
        #(diverse da owl:Thing). Richiede reasoner già avviato.
        parents = [p for p in cls.is_a if isinstance(p, ThingClass) and p is not Thing]
        return len(parents) == 0

    def stampa_individui_classe(nome_classe: str):
        #Stampa le istanze (individuals) della classe col nome IRI che contiene 'nome_classe'.
        cls = ontology.search_one(iri=f"*{nome_classe}")
        if not cls:
            print(f"Classe '{nome_classe}' non trovata.")
            return
        inst = list(cls.instances())
        if inst:
            print(f"\nIndividui della classe '{cls.name}':")
            for i in inst:
                print(f"- {i.name}")
        else:
            print(f"Nessun individuo per la classe '{cls.name}'.")

    def parse_gyear_literal(val):
        #Converte un literal xsd:gYear / integer in int sicuro.
        if val is None: return None
        s = str(val)
        try:
            return int(s)
        except:
            try:
                return val.year
            except:
                return None

    # === MENU PRINCIPALE ===
    while True:
        print("\nSeleziona un'operazione:"
              "\n1) Visualizza classi"
              "\n2) Visualizza proprietà d'oggetto"
              "\n3) Visualizza proprietà dei dati"
              "\n4) Esegui query"
              "\n5) Esci\n")
        menu_answer = input("Inserisci un valore: ").strip()

        if menu_answer == '1':
            # Chiedi se usare il reasoner
            usa_reasoner = input("\nMaterializzare inferenze con reasoner prima di elencare le classi? [s/N] ").strip().lower() == 's'
            if usa_reasoner:
                try:
                    with ontology:
                        sync_reasoner()  # richiede Java
                    print("→ Reasoner completato.")
                except Exception as e:
                    print(f"[AVVISO] Impossibile avviare il reasoner: {e}")
                    usa_reasoner = False

            solo_top = input("Mostrare SOLO le classi top-level (senza sottoclassi)? [s/N] ").strip().lower() == 's'

            classes = list(ontology.classes())
            if solo_top:
                if usa_reasoner:
                    classes = [c for c in classes if is_top_level_reasoned(c)]
                else:
                    classes = [c for c in classes if is_top_level_asserted(c)]

            print("\nCLASSI PRESENTI NELL'ONTOLOGIA:" + (" (top-level)" if solo_top else ""))
            for cls in sorted(classes, key=lambda c: c.name.lower()):
                print(f"- {cls.name}")

            while True:
                print("\nVuoi esplorare gli individui di una classe?"
                      "\n1) Videogioco"
                      "\n2) Genere"
                      "\n3) Durata"
                      "\n4) Periodo"
                      "\n5) Modalita"
                      "\n6) Publisher"
                      "\n7) No / indietro")
                class_answer = input("Scelta: ").strip()

                if   class_answer == '1': stampa_individui_classe("Videogioco")
                elif class_answer == '2': stampa_individui_classe("Genere")
                elif class_answer == '3': stampa_individui_classe("Durata")
                elif class_answer == '4': stampa_individui_classe("Periodo")
                elif class_answer == '5': stampa_individui_classe("Modalita")
                elif class_answer == '6': stampa_individui_classe("Publisher")
                elif class_answer == '7':
                    break
                else:
                    print("Scelta non valida.")

        elif menu_answer == '2':
            print("\nPROPRIETÀ D'OGGETTO:")
            for prop in sorted(ontology.object_properties(), key=lambda p: p.name.lower()):
                print(f"- {prop.name}")

        elif menu_answer == '3':
            print("\nPROPRIETÀ DEI DATI:")
            for prop in sorted(ontology.data_properties(), key=lambda p: p.name.lower()):
                print(f"- {prop.name}")

        elif menu_answer == '4':
            # === SOTTO-MENU QUERY ===
            videogioco_cls = ontology.search_one(iri="*Videogioco")
            if not videogioco_cls:
                print("Classe 'Videogioco' non trovata nell'ontologia.")
                continue

            while True:
                print("\nQUERY DISPONIBILI:"
                      "\n1) Videogiochi di un genere (es. Simulation, Action, Puzzle...)"
                      "\n2) Videogiochi rilasciati in un anno specifico"
                      "\n3) Videogiochi con più di N recensioni positive"
                      "\n4) Top 3 per rapporto recensioni (positive/(negative+1))"
                      "\n5) Indietro")
                choice = input("Scelta: ").strip()

                if choice == '1':
                    genre_name = input("Inserisci il nome del genere (es. Simulation, Action, Puzzle): ").strip()
                    genere_ind = ontology.search_one(iri=f"*{genre_name}")
                    if not genere_ind:
                        print(f"Genere '{genre_name}' non trovato (come individuo).")
                        continue

                    found = []
                    for vg in videogioco_cls.instances():
                        if hasattr(vg, "hasGenre") and (genere_ind in vg.hasGenre):
                            found.append(vg.name)

                    if found:
                        print("\nVideogiochi trovati:")
                        for n in found:
                            print(f"- {n}")
                    else:
                        print("Nessun videogioco trovato per quel genere.")

                elif choice == '2':
                    print("\nVIDEOGIOCHI RILASCIATI IN UN ANNO SPECIFICO")
                    year_str = input("Inserisci l'anno (es. 2007): ").strip()
                    try:
                        year_int = int(year_str)
                    except:
                        print("Anno non valido.")
                        continue

                    found = []
                    for vg in videogioco_cls.instances():
                        if hasattr(vg, "hasReleaseYear"):
                            values = vg.hasReleaseYear
                            if values:
                                val = _first_or_none(values)
                                try:
                                    if int(str(val)) == year_int:
                                        found.append(vg.name)
                                except:
                                    pass

                    if found:
                        print(f"\nVideogiochi rilasciati nel {year_int}:")
                        for n in found:
                            print(f"- {n}")
                    else:
                        print("Nessun videogioco trovato per quell'anno.")

                elif choice == '3':
                    thr_str = input("Soglia minimo di recensioni positive (es. 50000): ").strip()
                    try:
                        thr = int(thr_str)
                    except:
                        print("Valore non valido.")
                        continue

                    found = []
                    for vg in videogioco_cls.instances():
                        if hasattr(vg, "hasPositiveRatings"):
                            val = _first_or_none(vg.hasPositiveRatings)
                            try:
                                if val is not None and int(val) > thr:
                                    found.append((vg.name, int(val)))
                            except:
                                pass

                    if found:
                        found.sort(key=lambda t: t[1], reverse=True)
                        print(f"\nVideogiochi con > {thr} recensioni positive:")
                        for n, v in found:
                            print(f"- {n}: {v}")
                    else:
                        print("Nessun videogioco supera la soglia indicata.")

                elif choice == '4':
                    scored = []
                    for vg in videogioco_cls.instances():
                        pos = _first_or_none(getattr(vg, "hasPositiveRatings", []))
                        neg = _first_or_none(getattr(vg, "hasNegativeRatings", []))
                        try:
                            pos = int(pos) if pos is not None else 0
                            neg = int(neg) if neg is not None else 0
                            ratio = pos / (neg + 1.0)
                            scored.append((vg.name, pos, neg, ratio))
                        except:
                            pass

                    scored.sort(key=lambda t: t[3], reverse=True)
                    top = scored[:3]
                    if top:
                        print("\nTop 3 per rapporto (positive/(negative+1)):")
                        for name, p, n, r in top:
                            print(f"- {name}: +{p} / -{n} -> {r:.3f}")
                    else:
                        print("Nessun videogioco valutabile.")

                elif choice == '5':
                    break
                else:
                    print("Scelta non valida.")

        elif menu_answer == '5':
            print("Uscita dall'ontologia.")
            break

        else:
            print("Scelta non valida.")

if __name__ == "__main__":
    main_ontology()
