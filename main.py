import database


def print_header(title):
    print("\n" + "=" * 50)
    print(title)
    print("=" * 50)


def show_items(items):
    if not items:
        print("Aucun objet trouvé.")
        return

    for item in items:
        status = item["status"] or "Disponible"
        print(f"\nID: {item['id']}")
        print(f"  Nom:            {item['name']}")
        print(f"  Catégorie:      {item['category'] or '-'}")
        print(f"  Quantité:       {item['quantity']} {item['unit'] or ''}".rstrip())
        print(f"  Salle stockage: {item['location'] or '-'}")
        print(f"  Statut:         {status}")
        if status == "Emprunté":
            print(f"  Emprunté dans:  {item['borrowed_room'] or '-'}")
        if status == "Cassé":
            print(f"  Problème:       {item['damage_note'] or '-'}")
        print(f"  Notes:          {item['notes'] or '-'}")
        print(f"  Mise à jour:    {item['last_updated'] or '-'}")


def prompt_int(message, allow_empty=False, default=None):
    while True:
        value = input(message).strip()
        if value == "" and allow_empty:
            return default
        try:
            return int(value)
        except ValueError:
            print("Veuillez entrer un nombre entier.")


def prompt_text(message, allow_empty=False, default=None):
    value = input(message).strip()
    if value == "" and allow_empty:
        return default
    return value


def add_item_menu():
    print_header("Ajouter un objet")

    name = prompt_text("Nom : ")
    if not name:
        print("Le nom ne peut pas être vide. Objet non ajouté.")
        return

    category = prompt_text("Catégorie (ex. Produits chimiques, Verrerie) : ")
    quantity = prompt_int("Quantité : ")
    unit = prompt_text("Unité (ex. mL, g, pièces) : ")
    location = prompt_text("Salle de stockage (ex. Salle B204) : ")
    notes = prompt_text("Notes (optionnel) : ")

    database.add_item(name, category, quantity, unit, location, notes)
    print(f"\nObjet '{name}' ajouté avec succès.")


def list_items_menu():
    print_header("Tous les objets")
    items = database.get_all_items()
    show_items(items)
    print(f"\nNombre total d'objets : {len(items)}")


def search_items_menu():
    print_header("Rechercher un objet")
    keyword = prompt_text("Mot-clé (nom, catégorie, salle, statut ou problème) : ")
    if not keyword:
        print("Recherche annulée.")
        return

    results = database.search_items(keyword)
    show_items(results)
    print(f"\nRésultats : {len(results)}")


def update_item_menu():
    print_header("Modifier un objet")
    item_id = prompt_int("ID de l'objet à modifier : ")
    item = database.get_item_by_id(item_id)

    if item is None:
        print("Aucun objet trouvé avec cet ID.")
        return

    print("\nDétails actuels (appuyez sur Entrée pour garder la valeur) :")
    print(f"  Nom:            {item['name']}")
    print(f"  Catégorie:      {item['category'] or '-'}")
    print(f"  Quantité:       {item['quantity']}")
    print(f"  Unité:          {item['unit'] or '-'}")
    print(f"  Salle stockage: {item['location'] or '-'}")
    print(f"  Notes:          {item['notes'] or '-'}")
    print(f"  Statut:         {item['status'] or 'Disponible'}")
    if item["status"] == "Emprunté":
        print(f"  Emprunté dans:  {item['borrowed_room'] or '-'}")
    if item["status"] == "Cassé":
        print(f"  Problème:       {item['damage_note'] or '-'}")

    name = prompt_text(f"Nouveau nom [{item['name']}] : ", allow_empty=True, default=item["name"])
    category = prompt_text(
        f"Nouvelle catégorie [{item['category'] or '-'}] : ",
        allow_empty=True,
        default=item["category"],
    )
    quantity = prompt_int(
        f"Nouvelle quantité [{item['quantity']}] : ",
        allow_empty=True,
        default=item["quantity"],
    )
    unit = prompt_text(
        f"Nouvelle unité [{item['unit'] or '-'}] : ",
        allow_empty=True,
        default=item["unit"],
    )
    location = prompt_text(
        f"Nouvelle salle de stockage [{item['location'] or '-'}] : ",
        allow_empty=True,
        default=item["location"],
    )
    notes = prompt_text(
        f"Nouvelles notes [{item['notes'] or '-'}] : ",
        allow_empty=True,
        default=item["notes"],
    )

    database.update_item(item_id, name, category, quantity, unit, location, notes)
    print("\nObjet modifié avec succès.")


def update_quantity_menu():
    print_header("Modifier la quantité")
    item_id = prompt_int("ID de l'objet : ")
    item = database.get_item_by_id(item_id)

    if item is None:
        print("Aucun objet trouvé avec cet ID.")
        return

    print(f"\nObjet : {item['name']}")
    print(f"Quantité actuelle : {item['quantity']} {item['unit'] or ''}".rstrip())

    new_quantity = prompt_int("Nouvelle quantité : ")
    if new_quantity < 0:
        print("La quantité ne peut pas être négative.")
        return

    database.update_quantity(item_id, new_quantity)
    print("Quantité mise à jour avec succès.")


def delete_item_menu():
    print_header("Supprimer un objet")
    item_id = prompt_int("ID de l'objet à supprimer : ")
    item = database.get_item_by_id(item_id)

    if item is None:
        print("Aucun objet trouvé avec cet ID.")
        return

    print(f"\nVous allez supprimer : {item['name']} (ID {item['id']})")
    confirm = input("Êtes-vous sûr ? (o/n) : ").strip().lower()

    if confirm == "o":
        database.delete_item(item_id)
        print("Objet supprimé.")
    else:
        print("Suppression annulée.")


def borrow_item_menu():
    print_header("Emprunter un objet")
    item_id = prompt_int("ID de l'objet à emprunter : ")
    item = database.get_item_by_id(item_id)

    if item is None:
        print("Aucun objet trouvé avec cet ID.")
        return

    if item["status"] == "Emprunté":
        print(f"'{item['name']}' est déjà emprunté (salle : {item['borrowed_room'] or '-'}).")
        return

    if item["status"] == "Cassé":
        print(f"'{item['name']}' est signalé comme cassé et ne peut pas être emprunté.")
        return

    room = prompt_text("Salle où l'objet sera utilisé : ")
    if not room:
        print("La salle ne peut pas être vide. Emprunt annulé.")
        return

    database.borrow_item(item_id, room)
    print(f"\n'{item['name']}' est maintenant marqué comme emprunté dans la salle {room}.")


def return_item_menu():
    print_header("Rendre un objet")
    item_id = prompt_int("ID de l'objet à rendre : ")
    item = database.get_item_by_id(item_id)

    if item is None:
        print("Aucun objet trouvé avec cet ID.")
        return

    if item["status"] != "Emprunté":
        print(f"'{item['name']}' n'est pas marqué comme emprunté.")
        return

    database.return_item(item_id)
    print(f"\n'{item['name']}' est maintenant marqué comme disponible.")


def borrowed_items_menu():
    print_header("Objets empruntés (par salle)")
    items = database.get_borrowed_items()
    show_items(items)
    print(f"\nObjets empruntés : {len(items)}")


def report_broken_menu():
    print_header("Signaler du matériel cassé")
    item_id = prompt_int("ID de l'objet cassé : ")
    item = database.get_item_by_id(item_id)

    if item is None:
        print("Aucun objet trouvé avec cet ID.")
        return

    if item["status"] == "Cassé":
        print(f"'{item['name']}' est déjà signalé comme cassé.")
        return

    damage_note = prompt_text("Description du problème (optionnel) : ", allow_empty=True, default="")
    database.report_broken(item_id, damage_note)
    print(f"\n'{item['name']}' est maintenant signalé comme cassé.")


def repair_item_menu():
    print_header("Marquer un objet comme réparé")
    item_id = prompt_int("ID de l'objet réparé : ")
    item = database.get_item_by_id(item_id)

    if item is None:
        print("Aucun objet trouvé avec cet ID.")
        return

    if item["status"] != "Cassé":
        print(f"'{item['name']}' n'est pas signalé comme cassé.")
        return

    database.repair_item(item_id)
    print(f"\n'{item['name']}' est maintenant marqué comme disponible.")


def broken_items_menu():
    print_header("Objets cassés")
    items = database.get_broken_items()
    show_items(items)
    print(f"\nObjets cassés : {len(items)}")


def show_menu():
    print_header("Gestion d'inventaire du laboratoire")
    print("1. Ajouter un objet")
    print("2. Voir tous les objets")
    print("3. Rechercher un objet")
    print("4. Modifier un objet")
    print("5. Modifier la quantité")
    print("6. Emprunter un objet")
    print("7. Rendre un objet")
    print("8. Voir les objets empruntés")
    print("9. Signaler du matériel cassé")
    print("10. Marquer un objet comme réparé")
    print("11. Voir les objets cassés")
    print("12. Supprimer un objet")
    print("13. Quitter")


def main():
    database.init_db()

    while True:
        show_menu()
        choice = input("\nChoisissez une option (1-13) : ").strip()

        if choice == "1":
            add_item_menu()
        elif choice == "2":
            list_items_menu()
        elif choice == "3":
            search_items_menu()
        elif choice == "4":
            update_item_menu()
        elif choice == "5":
            update_quantity_menu()
        elif choice == "6":
            borrow_item_menu()
        elif choice == "7":
            return_item_menu()
        elif choice == "8":
            borrowed_items_menu()
        elif choice == "9":
            report_broken_menu()
        elif choice == "10":
            repair_item_menu()
        elif choice == "11":
            broken_items_menu()
        elif choice == "12":
            delete_item_menu()
        elif choice == "13":
            print("\nAu revoir !")
            break
        else:
            print("Option invalide. Veuillez choisir un nombre entre 1 et 13.")


if __name__ == "__main__":
    main()
