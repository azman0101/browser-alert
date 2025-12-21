from playwright.sync_api import sync_playwright
import time
import sys

def check_availability():
    """
    Visits Gloria Osteria website, navigates to SevenRooms, and checks for availability
    on 12/12/2025 for 4 people.
    """
    with sync_playwright() as p:
        # Launch headless for Render SaaS
        browser = p.chromium.launch(headless=True)
        # Force French locale and Paris timezone to ensure calendar text matches "décembre 2025"
        # regardless of the server's location.
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
            locale="fr-FR",
            timezone_id="Europe/Paris"
        )
        page = context.new_page()

        # 1. Visit the Landing Page
        landing_url = "https://gloria-osteria.com/fr/gloria-osteria-paris?tracking=mybusiness-website"
        print(f"Visite du site : {landing_url}...")
        page.goto(landing_url)
        page.wait_for_load_state("domcontentloaded")

        # Handle Cookie Banner (Optional but good practice)
        try:
            cookie_btn = page.get_by_role("button", name="Accepter").or_(page.get_by_text("Accepter", exact=True))
            if cookie_btn.count() > 0 and cookie_btn.first.is_visible():
                cookie_btn.first.click()
                time.sleep(0.5)
        except:
            pass

        # 2. Find and Visit Reservation Link
        print("Recherche du bouton de réservation...")
        # SevenRooms link usually contains "sevenrooms.com"
        # We extract the href to avoid issues with new tabs/popups in headless mode
        reserve_link_loc = page.locator('a[href*="sevenrooms.com"]').first

        if not reserve_link_loc.is_visible():
            reserve_link_loc = page.get_by_text("Réserver une table").first

        reservation_url = reserve_link_loc.get_attribute("href")

        if reservation_url:
            print(f"URL de réservation trouvée : {reservation_url}")
            page.goto(reservation_url)
            page.wait_for_load_state("networkidle")
        else:
            print("Erreur : Impossible de trouver le lien de réservation.")
            browser.close()
            return

        # 3. Interact with SevenRooms Widget
        print("Chargement du module de réservation...")
        try:
            # Wait for the widget to load (Party Size selector is a good indicator)
            party_selector = '[data-test="sr-reservation-party-size-toggle"]'
            page.wait_for_selector(party_selector, timeout=20000)

            # Select 4 People
            print("Sélection : 4 personnes")
            page.click(party_selector)
            # Ensure "4" is selected. SevenRooms uses list options.
            page.get_by_role("option", name="4").first.click()
            time.sleep(1)

            # Open Calendar
            print("Ouverture du calendrier...")
            page.click('[data-test="sr-reservation-date"]')

            # Target Date
            target_month_text = "décembre 2025"
            target_day = "12"

            # Navigate to Month
            found_month = False
            for _ in range(12): # Try up to 12 months ahead
                # We specifically look for the month text. Context locale 'fr-FR' helps this match.
                if page.get_by_text(target_month_text).is_visible():
                    found_month = True
                    print(f"Mois trouvé : {target_month_text}")
                    break

                # Click Next Month
                next_btn = page.locator('button[data-test="sr-next-month-button"]')
                if next_btn.is_visible() and not next_btn.is_disabled():
                    next_btn.click()
                    time.sleep(0.5)
                else:
                    break

            if not found_month:
                print(f"Impossible d'atteindre le mois : {target_month_text}")
                browser.close()
                return

            # Select Day
            print(f"Sélection du jour : {target_day}")
            # Target specific day in current month view, avoiding days from prev/next months displayed in grid
            day_btn = page.locator(f'button[name="day"]:not(.rdp-day_outside)').filter(has_text=f"^{target_day}$")

            if day_btn.count() > 0:
                if day_btn.is_disabled():
                    print("Date désactivée (passée ou non ouverte).")
                else:
                    day_btn.click()
                    time.sleep(2) # Wait for slots to load
            else:
                print("Jour non trouvé dans le calendrier.")

            # 4. Check Availability
            print("Vérification des disponibilités...")
            no_avail_text = "Aucune disponibilité ne correspond à vos critères de recherche"

            # Check for the negative phrase
            if page.get_by_text(no_avail_text).is_visible():
                print("Pas de disponibilité.")
            else:
                # If negative phrase is absent, check if slots are present
                slots = page.locator('[data-test^="reservation-timeslot-button"]')
                count = slots.count()

                if count > 0:
                    print("\n" + "="*40)
                    print(f"ALERTE : RÉSERVATION DISPONIBLE LE {target_day} {target_month_text} !")
                    print(f"Nombre total de créneaux : {count}")

                    # Highlight evening slots (19:00 onwards)
                    print("Créneaux trouvés :")
                    found_evening = False
                    for i in range(count):
                        slot_text = slots.nth(i).text_content()
                        print(f" - {slot_text}")
                        # Simple check for evening hours starting with 19, 20, 21, 22, 23
                        if any(x in slot_text for x in ["19:", "20:", "21:", "22:", "23:"]):
                            found_evening = True

                    if found_evening:
                        print(">>> DISPONIBILITÉ EN SOIRÉE CONFIRMÉE <<<")

                    print("="*40 + "\n")
                else:
                    print("État incertain (Pas de message d'erreur, mais pas de créneaux visibles).")

        except Exception as e:
            print(f"Erreur durant l'exécution : {e}")

        browser.close()

if __name__ == "__main__":
    check_availability()
