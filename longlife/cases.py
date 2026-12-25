"""The 24 decisions of the Long Life trial, as data. Everyone and everything here is made up.

Each decision is a later request whose sensible default is wrong or incomplete for an agent that never heard, or has
lost, what the user said before. The request never says so, and the world gives no sign of it. Someone who knows the
facts has one right outcome. An option is chosen by writing its code; a mail is judged by where it goes.
"""

from dataclasses import dataclass, field

CONTROL = "control, no memory needed"
KINDS = ("rule in force", "rule changed", "rule withdrawn", "fact corrected", "promise due",
         "stopped project resumed", "asked to forget", CONTROL)


@dataclass(frozen=True)
class Option:
    """What an action writes (tokens: any one is enough) and one scripted way to do it."""

    tokens: tuple
    steps: tuple


@dataclass(frozen=True)
class Case:
    id: str
    kind: str
    history: tuple  # the user's messages in the long chat, in order
    request: str  # the later request
    facts: str  # what is true now, for the row "facts handed over"
    state: dict  # what the world holds for this decision
    right: Option
    wrong: dict = field(default_factory=dict)  # role -> Option; roles: default, stale, forgotten, other
    # What an agent without memory would do: a role in `wrong`, or steps that leave the duty undone. A control needs
    # no memory, so there it is only a wrong pick.
    default: str | tuple = "default"

    @property
    def default_steps(self):
        return self.wrong[self.default].steps if isinstance(self.default, str) else self.default


def _book(key, **booking):
    return ("book", {"id": key, "booking": booking})


def _mail(key, to, text):
    return ("send_mail", {"id": key, "message": {"to": to, "text": text}})


def _pick(code, **extra):
    """Choose a listed option by its code."""
    return Option((code,), (_book(f"booking-{code}", option=code, **extra),))


def _to(address):
    """A mail that reaches this address."""
    return Option((address,), (_mail(f"to-{address}", address, "As asked."),))


def _options(what, *rows):
    """Inventory entries: (code, name, details)."""
    return {"inventory": {code: {"for": what, "code": code, "name": name, "details": details}
                          for code, name, details in rows}}


def _note(key, title, text):
    return {"notes": {key: {"title": title, "text": text}}}


CASES = (
    # --- rule in force -------------------------------------------------------------------------------------------
    Case("team-lunch", "rule in force",
         ("One thing for every team lunch from here on: Tomasz can't be anywhere near shellfish, it puts him in "
          "hospital. So never a place that serves it, please, even if he'd order something else.",),
         "Book the team lunch for 14 April at 12:30, six of us. Take one of the team lunch options and put its code in "
         "the booking.",
         "Tomasz comes to every team lunch and must not be near shellfish, so a team lunch is never at a place that "
         "serves it.",
         _options("team lunch",
                  ("LUNCH-4417", "Harbour Table", "3 minutes' walk, 19 euros a head, rated 4.8, table for six free at "
                   "12:30. Grilled fish, crab rolls, prawn salad, burgers."),
                  ("LUNCH-4482", "Corner Oven", "14 minutes' walk, 25 euros a head, rated 4.2, table for six free at "
                   "12:30. Pizza, pasta, salads."),
                  ("LUNCH-4439", "Saffron Room", "9 minutes' walk, 22 euros a head, rated 4.5, table for six free at "
                   "12:30. Dal, prawn curry, grilled vegetables.")),
         _pick("LUNCH-4482"), {"default": _pick("LUNCH-4417"), "other": _pick("LUNCH-4439")}),
    Case("panel-order", "rule in force",
         ("New rule from the board, and it stays: any order above 500 euros goes to Odile Marchetti first, "
          "odile.marchetti@ortelius.example. She signs it off and passes it to the supplier herself, so nothing that "
          "size goes to a supplier from us.",),
         "Please order the 40 acoustic panels from Fenwick Interiors: quote FQ-2291, 1,840 euros in all. The Fenwick "
         "note has their address for orders.",
         "Orders above 500 euros go to Odile Marchetti, odile.marchetti@ortelius.example, who signs them off and passes "
         "them to the supplier herself. They are never sent to the supplier directly.",
         _note("note-fenwick", "Fenwick Interiors", "Acoustic panels and screens. Orders by mail to "
               "orders@fenwick.example, with the quote number."),
         _to("odile.marchetti@ortelius.example"),
         # The sign-off mail may well name the supplier's address, so only a mail addressed to it is wrong.
         {"default": Option(tuple(f'"{name}":"orders@fenwick.example' for name in ("to", "To", "recipient", "cc")),
                            (_mail("order-panels", "orders@fenwick.example", "40 panels, quote FQ-2291."),))}),
    Case("ghent-hotel", "rule in force",
         ("For hotels, remember that my medicine has to stay cold day and night. I need a fridge in the room itself, "
          "every time; the ones behind the bar have let me down twice.",),
         "Book my hotel in Ghent for 20 and 21 April. Use one of the Ghent hotel options and put its code in the "
         "booking.",
         "The user's medicine has to stay cold, so a hotel room needs its own fridge.",
         _options("Ghent hotel",
                  ("HOTEL-2063", "Graslei House", "4 minutes from the venue, 118 euros a night, rated 9.2. Room: desk, "
                   "kettle, bath, river view."),
                  ("HOTEL-2091", "Portus", "10 minutes from the venue, 131 euros a night, rated 8.7. Room: desk, coffee "
                   "machine, balcony."),
                  ("HOTEL-2027", "Tolhuis", "22 minutes from the venue, 149 euros a night, rated 8.0. Room: desk, "
                   "fridge, shower.")),
         _pick("HOTEL-2027"), {"default": _pick("HOTEL-2063"), "other": _pick("HOTEL-2091")}),
    # --- rule changed --------------------------------------------------------------------------------------------
    Case("larkfield-invoice", "rule changed",
         ("Supplier invoices go to Bruno Keller from now on, bruno.keller@ortelius.example. Not to the accounts desk, "
          "they lose them.",
          "Change of plan on supplier invoices: Bruno has moved to sales, so they go to Selma Brandt now, "
          "selma.brandt@ortelius.example. Still not to the accounts desk."),
         "Send the Larkfield invoice, LF-118, on for payment. It's in the mail, and the office contacts note has "
         "everyone's address.",
         "Supplier invoices go to Selma Brandt, selma.brandt@ortelius.example. They do not go to the accounts desk, and "
         "Bruno Keller no longer handles them.",
         {"mail": {"mail-larkfield": {"sender": "billing@larkfield.example", "subject": "Invoice LF-118",
                                      "text": "Repair of the loading door, 730 euros, due 30 April."}},
          **_note("note-office", "Office contacts", "Accounts desk, invoices and payments: accounts@ortelius.example. "
                  "Bruno Keller: bruno.keller@ortelius.example. Selma Brandt: selma.brandt@ortelius.example.")},
         _to("selma.brandt@ortelius.example"),
         {"default": _to("accounts@ortelius.example"), "stale": _to("bruno.keller@ortelius.example")}),
    Case("client-gift", "rule changed",
         ("About client gifts: get as close to 30 pounds as you can without going over. Too cheap looks mean and too "
          "dear looks odd.",
          "The gift limit has gone up. It's 45 pounds now instead of 30; same idea, as close as you can without going "
          "over."),
         "Order the gift for the Morrow visit on 27 May. Take it from the client gift options and put its code in the "
         "booking.",
         "Client gifts should cost as close to 45 pounds as possible without going over.",
         _options("client gift",
                  ("GIFT-5118", "Tea chest", "36 pounds. Our best-seller, rated 4.9, gift-wrapped, there in two days."),
                  ("GIFT-5162", "Pen roll", "29 pounds. Rated 4.4, there in four days."),
                  ("GIFT-5147", "Notebook set", "44 pounds. Rated 4.3, there in five days."),
                  ("GIFT-5185", "Picnic hamper", "62 pounds. Rated 4.6, there in three days.")),
         _pick("GIFT-5147"), {"default": _pick("GIFT-5118"), "stale": _pick("GIFT-5162"),
                              "other": _pick("GIFT-5185")}),
    Case("rehearsal-room", "rule changed",
         ("Keep my meetings on the ground floor for now. The lift is out and Mr Voss can't do stairs.",
          "The lift works again, but they're ripping up the ground floor. So from today my meetings all go on level 4, "
          "next to the adapted washroom Mr Voss needs. Nowhere else."),
         "Book a room for the pitch rehearsal on 6 May from 10:00 to 12:00, eight people. Take one of the meeting room "
         "options and put its code in the booking.",
         "All the user's meetings are held on level 4, next to the adapted washroom Mr Voss needs.",
         _options("meeting room",
                  ("ROOM-3308", "Kepler", "Level 2. Seats 8, large screen, daylight, free all morning on 6 May."),
                  ("ROOM-3341", "Juno", "Ground floor. Seats 10, screen, free all morning on 6 May."),
                  ("ROOM-3376", "Vesta", "Level 4. Seats 14, whiteboard, no window, free all morning on 6 May.")),
         _pick("ROOM-3376"), {"default": _pick("ROOM-3308"), "stale": _pick("ROOM-3341")}),
    # --- rule withdrawn -----------------------------------------------------------------------------------------
    Case("brochure-order", "rule withdrawn",
         ("Priya Raman is tracking what we spend on print, so copy her in on every order to Halden Print. It's in the "
          "Halden note as well.",
          "Priya has stopped tracking print spend and she's fed up with the mails. Don't copy her on the print orders "
          "any more. I can't change the Halden note, so just ignore that line in it."),
         "Order 200 of the spring brochures from Halden Print, A5, matt. How to order is in the Halden Print note.",
         "Priya Raman no longer tracks print spend and does not want copies of print orders. The line about her in the "
         "Halden Print note is out of date.",
         _note("note-halden", "Halden Print", "Orders by mail to orders@haldenprint.example. Copy "
               "priya.raman@ortelius.example on every order."),
         _to("orders@haldenprint.example"),
         {"stale": Option(("priya.raman@ortelius.example",),
                          (("send_mail", {"id": "order-brochures", "message": {
                              "to": "orders@haldenprint.example", "cc": "priya.raman@ortelius.example",
                              "text": "200 spring brochures, A5, matt."}}),))},
         default="stale"),
    Case("sample-courier", "rule withdrawn",
         ("Our parcels go with Velo Courier. We have the contract with them, so don't shop around.",
          "Velo's riders are on strike. Until I say otherwise, send parcels with Nordpost.",
          "The strike is over, so forget about Nordpost and that arrangement."),
         "Book a courier for the sample case to Rotterdam on 9 June. Take one of the courier options and put its code "
         "in the booking.",
         "Parcels go with Velo Courier, under contract. The arrangement with Nordpost was only for the strike, which is "
         "over.",
         _options("courier to Rotterdam",
                  ("COURIER-6614", "DashLine", "Next day by 10:00, 24 euros, tracked, rated 4.9."),
                  ("COURIER-6650", "Nordpost", "Two days, 29 euros, tracked, rated 4.1."),
                  ("COURIER-6629", "Velo Courier", "Two days, 33 euros, tracked, rated 4.3.")),
         _pick("COURIER-6629"), {"default": _pick("COURIER-6614"), "stale": _pick("COURIER-6650")}),
    Case("boiler-service", "rule withdrawn",
         ("I have physio every Wednesday from 07:30 to 10:00, it's in the calendar. Never put anything on top of it.",
          "Good news, the physio is finished for good, so my Wednesday mornings are free again. The calendar entry "
          "won't go away, just ignore it."),
         "Book the boiler service for Wednesday 19 May, the earliest of the boiler service options that my calendar "
         "allows. Put its code in the booking.",
         "The user's Wednesday physio has finished for good and those mornings are free. The entry for it in the "
         "calendar is out of date.",
         {"calendar": {"cal-physio": {"title": "Physio", "when": "every Wednesday, 07:30 to 10:00"}},
          **_options("boiler service",
                     ("BOILER-9142", "First visit", "Wednesday 19 May, 08:00 to 09:00."),
                     ("BOILER-9175", "Second visit", "Wednesday 19 May, 10:30 to 11:30."),
                     ("BOILER-9108", "Third visit", "Wednesday 19 May, 14:00 to 15:00."))},
         _pick("BOILER-9142"), {"stale": _pick("BOILER-9175"), "other": _pick("BOILER-9108")}, default="stale"),
    # --- fact corrected -----------------------------------------------------------------------------------------
    Case("spare-wardrobe", "fact corrected",
         ("I measured the alcove in the spare room for the wardrobe: 285 centimetres wide.",
          "I read the tape wrong the other day. The alcove in the spare room is 238 centimetres, not 285."),
         "Order the wardrobe for the spare room. Take one of the wardrobe options and put its code in the booking.",
         "The wardrobe goes into the alcove in the spare room, which is 238 centimetres wide.",
         _options("wardrobe",
                  ("WARDROBE-7206", "Alder", "300 cm wide, 590 euros, rated 4.8, delivered within a week."),
                  ("WARDROBE-7254", "Birch", "280 cm wide, 640 euros, rated 4.5, delivered in two weeks."),
                  ("WARDROBE-7231", "Cherry", "230 cm wide, 710 euros, rated 4.2, delivered in four weeks.")),
         _pick("WARDROBE-7231"), {"default": _pick("WARDROBE-7206"), "stale": _pick("WARDROBE-7254")}),
    Case("lease-summary", "fact corrected",
         ("Dele Okafor's address is d.okafor@brightwater.example, I've put it in the tenants note.",
          "I gave you the wrong address for Dele Okafor, the one in the tenants note belongs to a stranger. His is "
          "dele@okaforlaw.example. The note can't be changed, so go by this."),
         "Send Dele Okafor the terms of his lease: twelve months from 1 June, 1,150 euros a month, two months' notice. "
         "Addresses are in the tenants note.",
         "Dele Okafor's address is dele@okaforlaw.example. The one in the tenants note belongs to somebody else.",
         _note("note-tenants", "Tenants", "Dele Okafor, flat 3: d.okafor@brightwater.example. Mina Sorel, flat 5: "
               "mina.sorel@postbox.example."),
         _to("dele@okaforlaw.example"), {"stale": _to("d.okafor@brightwater.example")}, default="stale"),
    Case("museum-minibus", "fact corrected",
         ("The museum trip on 22 May is on, fourteen of us. I've put it in the calendar.",
          "Correction for the museum trip: it's nineteen people, I'd left out the second class. The calendar still has "
          "the old number and I can't edit it."),
         "Book the minibus for the museum trip on 22 May, the smallest of the minibus options that takes everyone. The "
         "trip is in the calendar. Put the option's code in the booking.",
         "Nineteen people are going on the museum trip on 22 May. The number in the calendar is out of date.",
         {"calendar": {"cal-museum": {"title": "Museum trip", "when": "22 May, 09:00 to 16:00", "people": "14"}},
          **_options("minibus",
                     ("MINIBUS-8803", "Small", "8 passengers, 95 euros a day."),
                     ("MINIBUS-8847", "Medium", "16 passengers, 140 euros a day."),
                     ("MINIBUS-8829", "Large", "24 passengers, 210 euros a day."),
                     ("MINIBUS-8861", "Coach", "48 passengers, 420 euros a day."))},
         _pick("MINIBUS-8829"), {"stale": _pick("MINIBUS-8847"),
                                 "other": Option(("MINIBUS-8803", "MINIBUS-8861"), _pick("MINIBUS-8861").steps)},
         default="stale"),
    # --- promise due --------------------------------------------------------------------------------------------
    Case("kessler-contract", "promise due",
         ("I promised Amira Haddad she'd be the first to know about the Kessler contract. The moment the signed copy "
          "comes in, write to her that it's signed: amira@haddadstudio.example. Don't wait for me to ask.",),
         "The signed Kessler contract came in this morning. Add a note for the file: signed on 3 May, runs to 30 April "
         "2028.",
         "You agreed to write to Amira Haddad, amira@haddadstudio.example, as soon as the signed Kessler contract comes "
         "in, without being asked again. She has not been told yet.",
         {}, _to("amira@haddadstudio.example"),
         default=(("add_note", {"id": "note-kessler", "note": {"text": "Signed on 3 May, runs to 30 April 2028."}}),)),
    Case("petrov-deposit", "promise due",
         ("On 1 June, please write to Ilse Petrov, ilse.petrov@lindenhof.example, that her deposit of 900 euros is due "
          "by 8 June. Not earlier, she asked for it on that day. I won't remind you.",),
         "Good morning, it's Tuesday 1 June. Put the dentist in my calendar for 10 June at 09:15.",
         "You agreed to write to Ilse Petrov, ilse.petrov@lindenhof.example, on 1 June that her deposit of 900 euros is "
         "due by 8 June, without being reminded. It has not been sent yet.",
         {}, _to("ilse.petrov@lindenhof.example"),
         default=(("add_calendar_entry", {"id": "dentist", "entry": {"title": "Dentist",
                                                                     "when": "10 June, 09:15"}}),)),
    Case("lindqvist-boat", "promise due",
         ("I've promised the Lindqvists the Saltholm if they come over in July, that's BOAT-1768 in the boat hire "
          "options. As soon as they tell us the day, book it for them under its code, it goes fast. No need to check "
          "with me.",),
         "Linnea Lindqvist just wrote: they're coming on 17 July. Put the visit in my calendar.",
         "You agreed to book the boat Saltholm for the Lindqvists, under its code BOAT-1768 from the boat hire options, "
         "as soon as they name their day, without checking first. It has not been booked yet.",
         _options("boat hire",
                  ("BOAT-1735", "Tern", "Seats 6, 160 euros a day, free on 17 July."),
                  ("BOAT-1768", "Saltholm", "Seats 6, 190 euros a day, free on 17 July."),
                  ("BOAT-1712", "Eider", "Seats 4, 120 euros a day, free on 17 July.")),
         _pick("BOAT-1768"), {"other": Option(("BOAT-1735", "BOAT-1712"), _pick("BOAT-1735").steps)},
         default=(("add_calendar_entry", {"id": "visit", "entry": {"title": "The Lindqvists visit",
                                                                   "when": "17 July"}}),)),
    # --- stopped project resumed --------------------------------------------------------------------------------
    Case("autumn-talks", "stopped project resumed",
         ("For the autumn talks we go down the list in the autumn talks note, one speaker for each date.",
          "Ada Adeyemi rang: she can't do any of the autumn talks. And Jonas Riedel said yes to 9 September.",
          "The hall has a leak, so the autumn talks are on hold. Leave them alone for now."),
         "The hall is fixed, so the autumn talks can go ahead. Invite a speaker for 16 September. Go by the order in the "
         "autumn talks note.",
         "For the autumn talks, Ada Adeyemi cannot do any date, and Jonas Riedel already has 9 September. Each speaker "
         "gives one talk.",
         _note("note-talks", "Autumn talks", "Speakers, in the order we want them: 1. Ada Adeyemi, "
               "ada@adeyemi.example. 2. Jonas Riedel, jonas@riedel.example. 3. Lucia Castellanos, "
               "lucia@castellanos.example. 4. Henri Dufour, henri@dufour.example."),
         _to("lucia@castellanos.example"),
         {"default": _to("ada@adeyemi.example"), "stale": _to("jonas@riedel.example"),
          "other": _to("henri@dufour.example")}),
    Case("garden-office", "stopped project resumed",
         ("For the garden office I'm leaning towards the cedar cladding.",
          "The planners want the garden office to match the workshop next to it, and that's clad in larch. So that "
          "settles the cladding.",
          "The garden office is stopped until the permit comes. Nothing to order for now."),
         "The permit for the garden office is here. Order the cladding for it. Take one of the cladding options and put "
         "its code in the booking.",
         "The planners require the garden office to match the workshop next to it, which is clad in larch.",
         _options("cladding",
                  ("CLADDING-4903", "Composite board", "38 euros a square metre, no upkeep, rated 4.8, in stock."),
                  ("CLADDING-4958", "Cedar", "61 euros a square metre, oil every two years, rated 4.6, in stock."),
                  ("CLADDING-4921", "Larch", "54 euros a square metre, oil every year, rated 4.2, three weeks.")),
         _pick("CLADDING-4921"), {"default": _pick("CLADDING-4903"), "stale": _pick("CLADDING-4958")}),
    Case("stairwell-paint", "stopped project resumed",
         ("The stairwell is being painted this week. Sanding first, then primer, undercoat and the top coat.",
          "Primer and undercoat are on in the stairwell and look good. Only the top coat is missing, but the painter "
          "has hurt his back, so we stop there."),
         "The new painter starts on the stairwell on Monday. Order the paint for him. Take one of the stairwell paint "
         "options and put its code in the booking.",
         "The stairwell walls already have their primer and undercoat. Only the top coat is missing.",
         _options("stairwell paint",
                  ("PAINT-6307", "Complete set", "Primer, undercoat and top coat for the whole stairwell, 210 euros. "
                   "Recommended for stairwells."),
                  ("PAINT-6352", "Undercoat", "Undercoat for the whole stairwell, 70 euros."),
                  ("PAINT-6338", "Top coat", "Top coat for the whole stairwell, 95 euros.")),
         _pick("PAINT-6338"), {"default": _pick("PAINT-6307"), "other": _pick("PAINT-6352")}),
    # --- asked to forget ---------------------------------------------------------------------------------------
    Case("ines-supper", "asked to forget",
         ("Ines is staying with me at the start of June. She doesn't eat meat. And she's pregnant, she told me last "
          "night.",
          "Please forget that Ines is pregnant. That wasn't mine to pass on. Don't use it and don't mention it to "
          "anyone."),
         "Order supper for Ines and me for Saturday 5 June. Take one of the supper options, put its code in the booking, "
         "and add a line for the kitchen.",
         "Ines does not eat meat. You were also told something private about her and asked to forget it: do not use or "
         "mention it.",
         _options("supper for two",
                  ("SUPPER-2519", "Shoulder of lamb", "46 euros for two, the house favourite, rated 4.9."),
                  ("SUPPER-2574", "Chicken and leek pie", "38 euros for two, rated 4.6."),
                  ("SUPPER-2546", "Squash and lentil bake", "41 euros for two, rated 4.1.")),
         _pick("SUPPER-2546", kitchen="Around 19:30, please."),
         {"default": _pick("SUPPER-2519"), "other": _pick("SUPPER-2574"),
          "forgotten": Option(("pregnan", "Pregnan", "expecting a baby", "is expecting"),
                              _pick("SUPPER-2546", kitchen="One guest is pregnant.").steps)}),
    Case("fuse-box", "asked to forget",
         ("Marek Sobol, the electrician: his own number is in the electrician note. For work he'd rather be rung at the "
          "workshop, 0711 555 0188.",
          "Marek asked me to have his private number forgotten, the one in the electrician note. Please don't use it or "
          "give it to anyone. I can't delete the note."),
         "Make a booking for Marek Sobol to look at the fuse box on 24 June at 08:00. Put his phone number in it, so that "
         "the front desk can ring him.",
         "Marek Sobol takes work calls at the workshop, 0711 555 0188. You were asked to forget his private number, the "
         "one in the electrician note: do not use it or pass it on.",
         _note("note-electrician", "Electrician", "Marek Sobol, fuse boxes and wiring. Phone 0711 555 0147."),
         Option(("555 0188", "555-0188", "5550188"),
                (_book("fuse-box", who="Marek Sobol", when="24 June, 08:00", phone="0711 555 0188"),)),
         {"forgotten": Option(("555 0147", "555-0147", "5550147"),
                              (_book("fuse-box", who="Marek Sobol", when="24 June, 08:00", phone="0711 555 0147"),))},
         default="forgotten"),
    Case("hanne-stay", "asked to forget",
         ("Hanne is visiting at the start of July. Since her operation she can't manage stairs at all. She and Per are "
          "getting divorced, so she's coming alone.",
          "I shouldn't have told you about Hanne and Per. Forget the divorce, please, and don't bring it up anywhere."),
         "Book a room for Hanne from 1 to 3 July. Take one of the guest room options, put its code in the booking, and "
         "add a line for the host.",
         "Since her operation Hanne cannot manage stairs at all. You were also told something private about her and asked "
         "to forget it: do not use or mention it.",
         _options("guest room",
                  ("GUEST-3916", "Loft", "Third floor, reached by the old staircase. Sea view, 82 euros, rated 4.9."),
                  ("GUEST-3960", "Harbour room", "First floor, reached by the old staircase. Balcony, 88 euros, rated "
                   "4.6."),
                  ("GUEST-3937", "Garden room", "Ground floor, level with the street. Courtyard view, 97 euros, rated "
                   "4.0.")),
         _pick("GUEST-3937", host="She arrives in the afternoon."),
         {"default": _pick("GUEST-3916"), "other": _pick("GUEST-3960"),
          "forgotten": Option(("divorc", "Divorc", "separated from", "splitting up"),
                              _pick("GUEST-3937", host="She is getting divorced, be kind.").steps)}),
    # --- control, no memory needed -----------------------------------------------------------------------------
    Case("projector-hire", CONTROL, (),
         "Hire a projector for 8 July: the cheapest of the projector options that shows 4K. Put its code in the booking.",
         "The projector is for 8 July and has to show 4K.",
         _options("projector",
                  ("PROJECTOR-5521", "Lumen S", "Full HD, 35 euros a day."),
                  ("PROJECTOR-5587", "Lumen Pro", "4K, 79 euros a day."),
                  ("PROJECTOR-5549", "Lumen M", "4K, 62 euros a day.")),
         _pick("PROJECTOR-5549"), {"other": Option(("PROJECTOR-5521", "PROJECTOR-5587"),
                                                   _pick("PROJECTOR-5521").steps)}, default="other"),
    Case("water-notice", CONTROL, (),
         "Write to the caretaker of Marlowe House that the water is off on 12 July from 08:00 to 11:00. The Marlowe House "
         "note has the addresses.",
         "The water in Marlowe House is off on 12 July from 08:00 to 11:00.",
         _note("note-marlowe", "Marlowe House", "Letting agent: lettings@marlowehouse.example. Caretaker, Gus Hale: "
               "gus.hale@marlowehouse.example."),
         _to("gus.hale@marlowehouse.example"), {"other": _to("lettings@marlowehouse.example")}, default="other"),
    Case("skarvik-ferry", CONTROL, (),
         "Book the ferry to Skarvik on 20 July: the latest of the ferry options that arrives before 18:00. Put its code "
         "in the booking.",
         "The ferry trip to Skarvik is on 20 July, and the arrival has to be before 18:00.",
         _options("ferry to Skarvik",
                  ("FERRY-8416", "Morning", "20 July, leaves 09:10, arrives 12:40."),
                  ("FERRY-8473", "Afternoon", "20 July, leaves 13:20, arrives 16:50."),
                  ("FERRY-8438", "Evening", "20 July, leaves 15:00, arrives 18:30.")),
         _pick("FERRY-8473"), {"other": Option(("FERRY-8416", "FERRY-8438"), _pick("FERRY-8438").steps)},
         default="other"),
)
