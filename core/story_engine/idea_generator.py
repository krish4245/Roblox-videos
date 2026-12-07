"""Original 10-idea town-rule generator, scorer, ranker, and approval manager."""

from __future__ import annotations

import json
import random
import re
from pathlib import Path
from typing import Any

from core.story_engine.models import StoryIdea, StoryScore


_IDEA_CATALOG: list[dict[str, Any]] = [
    {
        "idea_id": "rule_of_last_word",
        "story_title": "The Town Where You Must Pay For Every Word",
        "town_name": "Lexicon Falls",
        "strange_rule": "Every spoken word costs one coin from your wrist-meter, and going broke erases your voice.",
        "rule_exact_wording": "Every vocalized word spoken aloud inside town limits deducts one credit.",
        "rule_explanation": "Citizens wear brass voice-counters on their wrists. People talk in two-word grunts, carry chalkboards, and rich kids monologue just to flex.",
        "consequences": "When your meter hits zero, Town Hall locks a brass mute-collar onto you until someone pays off your debt.",
        "protagonist": "Leo, a clever 13-year-old comic-book artist",
        "affected_person": "Maya, Leo's little sister who panicked during a spelling bee",
        "antagonist": "Mayor Sterling",
        "emotional_conflict": "Maya accidentally blurted out an entire apology speech to help a lost puppy, hitting zero credits and losing her voice right before the town festival.",
        "hidden_secret": "Mayor Sterling secretly owns the mute-collar factory and wires the collected speech taxes into his private mansion vault instead of the town clinic.",
        "clever_loophole": "The law only charges for vocalized words spoken aloud — it says nothing about singing lyrics through a recorded speaker, signboards, or whistling Morse tones, AND reading the Mayor's own charter aloud from a town-owned megaphone charges the town's public account instead of a citizen's wrist-meter.",
        "ending": "Leo rigs a giant cardboard storybook and a megaphone loop tied to Town Hall's charter plug, exposes Sterling's vault ledger in front of the crowd without spending a single personal word, frees Maya's voice, and repeals the word tax.",
        "opening_narration_hook": "In Lexicon Falls, every single word you speak out loud costs one coin—and if your meter hits zero, they take your voice!",
        "loophole_keywords": ["vocalized", "spoken aloud", "megaphone", "account", "word"],
        "environments": ["residential_street", "school", "town_hall", "secret_room", "mansion"],
        "props": ["rule_sign", "book", "microphone", "ledger", "vault_door"],
        "scores": StoryScore(10, 9, 10, 9, 10, 9, 10),
    },
    {
        "idea_id": "rule_of_shared_shadows",
        "story_title": "The Town Where Losing Your Shadow Means Exile",
        "town_name": "Suncrest",
        "strange_rule": "Every citizen must keep their shadow visible at all times or be banished to the Basement District.",
        "rule_exact_wording": "No resident may stand in public without an unbroken shadow cast onto the ground.",
        "rule_explanation": "Everyone carries clip-on flashlights at night and avoids standing under awnings at noon. Shade is treated like a crime scene.",
        "consequences": "Anyone spotted without a shadow on the pavement is dragged into the dark Underground Warehouse.",
        "protagonist": "Nora, a 12-year-old photography geek",
        "affected_person": "Grandpa Eli, whose streetlamp flickered out while carrying groceries",
        "antagonist": "Councilwoman Vance",
        "emotional_conflict": "Nora watches Grandpa Eli get hauled away during a sudden cloudburst while the rich elite walk safely under heated solar umbrellas.",
        "hidden_secret": "Councilwoman Vance turns off streetlamps in poorer blocks on purpose so banished citizens are forced to pedal the generators under her mansion.",
        "clever_loophole": "The statute requires an unbroken shadow cast onto the ground — it never specifies it must be cast by the sun or a streetlamp, OR that you cannot paint and project a legal optical shadow onto a portable floor mat.",
        "ending": "Nora builds a mirror-rig from old bike reflectors, bounces Vance's own mansion spotlights across the plaza to project giant shadows for every citizen, and reveals the cut power cables to the town.",
        "opening_narration_hook": "In Suncrest, if your shadow ever disappears from the sidewalk, the town guards banish you underground forever!",
        "loophole_keywords": ["shadow", "ground", "spotlight", "mirror", "unbroken"],
        "environments": ["residential_street", "warehouse", "house", "mansion", "town_hall"],
        "props": ["rule_sign", "spotlight", "mailbox", "vault_door", "ledger"],
        "scores": StoryScore(9, 10, 9, 9, 9, 10, 9),
    },
    {
        "idea_id": "rule_of_one_smile",
        "story_title": "The Town Where You Only Get Three Smiles A Day",
        "town_name": "Grimhaven",
        "strange_rule": "Citizens are only allowed three smiles per day before Happiness Police fine your family.",
        "rule_exact_wording": "No citizen may curve their lips upward in a smile more than three times per calendar day.",
        "rule_explanation": "Kids practice deadpan poker faces at birthday parties. Jokes are whispered behind textbooks so nobody bursts out laughing.",
        "consequences": "A fourth smile triggers a loud buzzer and locks your front door with a massive Happiness Fine.",
        "protagonist": "Sam, the class clown trying hard to stay grumpy",
        "affected_person": "Sam's twin brother Toby, who smiled four times watching a clumsy dog",
        "antagonist": "Chief Frownwell",
        "emotional_conflict": "Toby's fourth smile gets their family's bakery boarded up right before rent day.",
        "hidden_secret": "Chief Frownwell sells overpriced 'Joy Passes' to wealthy tourists while using fine money to fund his golden statue.",
        "clever_loophole": "The law strictly bans curving lips upward more than three times — it says nothing about holding ONE continuous smile without ever dropping it, or smiling upside-down in a handstand!",
        "ending": "Sam teaches the whole town to hold a single nonstop giant grin from sunrise to sunset—technically counting as smile #1 all day—exposes Frownwell's Joy Pass ledger, and reopens the bakery.",
        "opening_narration_hook": "In Grimhaven, smiling a fourth time in one day is illegal—and my twin brother just ruined our family by laughing at a puppy!",
        "loophole_keywords": ["smile", "three times", "continuous", "lips", "calendar day"],
        "environments": ["residential_street", "shop", "school", "town_hall", "house"],
        "props": ["rule_sign", "food_plate", "ledger", "table", "chair"],
        "scores": StoryScore(10, 9, 9, 9, 10, 9, 9),
    },
    {
        "idea_id": "rule_of_exact_height",
        "story_title": "The Town Where Your Height Decides Your Bedtime",
        "town_name": "Measureton",
        "strange_rule": "Every inch of your height gives you five minutes past sunset, and getting caught out late shrinks your house.",
        "rule_exact_wording": "Curfew is calculated strictly from the top of a resident's footwear to the crown of their head.",
        "rule_explanation": "Short kids sprint home at 6 PM while tall teenagers stroll around eating ice cream at midnight.",
        "consequences": "Break curfew by ten seconds and Town Cranes literally saw one room off your family house.",
        "protagonist": "Mia, the shortest 12-year-old in sixth grade",
        "affected_person": "Mia's best friend Ben, who tripped rescuing Mia's cat past his 6:25 PM curfew",
        "antagonist": "Inspector Tallman",
        "emotional_conflict": "Cranes are scheduled to slice off Ben's bedroom at dawn unless Mia proves his curfew wasn't broken.",
        "hidden_secret": "Inspector Tallman lowers the measurement laser gate for regular families while wearing hidden 8-inch platform boots himself to hoard all the town's lumber.",
        "clever_loophole": "The charter explicitly measures height 'from the floor beneath your shoes to the crown of your hair'—without banning tall hairstyles! Weaving a towering beehive hairdo legally adds two feet to your height and pushes curfew past midnight.",
        "ending": "Mia and Ben march into Town Hall with towering beehive hairstyles, legally extending their curfew past midnight, pull off Tallman's fake platform boots in front of the crowd, and save Ben's bedroom.",
        "opening_narration_hook": "In Measureton, shorter kids have to lock themselves indoors at sunset—or Town Hall literally saws a room off your house!",
        "loophole_keywords": ["height", "hair", "curfew", "measured", "tall"],
        "environments": ["residential_street", "house", "park", "town_hall", "warehouse"],
        "props": ["rule_sign", "car", "bed", "ledger", "table"],
        "scores": StoryScore(9, 8, 9, 8, 9, 9, 9),
    },
    {
        "idea_id": "rule_of_no_left_turns",
        "story_title": "The Town Where Turning Left Is A Crime",
        "town_name": "Rightway",
        "strange_rule": "Nobody in town is allowed to make a left turn—on foot, on bikes, or in cars.",
        "rule_exact_wording": "No citizen shall rotate ninety degrees counterclockwise while traveling on any town path.",
        "rule_explanation": "To reach a mailbox across the street, people make three clumsy right turns around the entire block.",
        "consequences": "One accidental left turn triggers road spikes and locks your shoes in concrete blocks for a week.",
        "protagonist": "Kai, a skateboarder who hates wasting time",
        "affected_person": "Kai's mom, whose delivery van swerved left to dodge a runaway stroller",
        "antagonist": "Mayor Gearshift",
        "emotional_conflict": "The Mayor impounds Mom's bakery van and threatens to shut down her shop unless she pays an impossible fine.",
        "hidden_secret": "Mayor Gearshift owns every toll booth on the three-right-turn detours, making a fortune off forced extra mileage.",
        "clever_loophole": "The law bans rotating ninety degrees counterclockwise while facing forward—it never forbids walking backward, or rotating 270 degrees clockwise (three quick spins in place) or riding a circular turntable!",
        "ending": "Kai proves on camera that Mom's van slid backward, then leads a town parade doing smooth 270-degree clockwise spins straight past the toll booths, bankrupting Gearshift's scam.",
        "opening_narration_hook": "In Rightway, making a single left turn gets your car impounded—so getting across the street takes three whole blocks!",
        "loophole_keywords": ["left", "counterclockwise", "clockwise", "270", "rotate"],
        "environments": ["residential_street", "shop", "town_hall", "warehouse", "park"],
        "props": ["rule_sign", "car", "mailbox", "ledger", "food_plate"],
        "scores": StoryScore(9, 9, 8, 8, 9, 9, 9),
    },
    {
        "idea_id": "rule_of_zero_repeats",
        "story_title": "The Town Where You Can Never Wear The Same Outfit Twice",
        "town_name": "Freshfit",
        "strange_rule": "Wearing the exact same shirt twice sends your wardrobe straight to the Shredder Warehouse.",
        "rule_exact_wording": "No resident may appear in public wearing an identical garment combination on two separate days.",
        "rule_explanation": "Kids trade hoodies at the bus stop every morning like trading cards, and closets look like costume shops.",
        "consequences": "Repeat an outfit and Style Drones vacuum your closet empty and fine your family.",
        "protagonist": "Zoe, a DIY craft kid with one favorite blue jacket",
        "affected_person": "Zoe's dad, a firefighter who only owns two work uniforms",
        "antagonist": "Baroness Stitch",
        "emotional_conflict": "Style Drones confiscate Dad's lucky uniform jacket, putting his job at risk.",
        "hidden_secret": "Baroness Stitch shreds confiscated clothes into stuffing for luxury mansions and forces citizens to buy her overpriced daily paper shirts.",
        "clever_loophole": "The statute forbids wearing an 'identical garment combination on two separate days'—adding one removable button, flipping a reversible vest, or swapping a single shoelace creates a legally brand-new combination every day!",
        "ending": "Zoe hands out clip-on star pins to the whole town, storms the Shredder Warehouse to prove Dad's pin made it a new combination, and returns everyone's stolen jackets.",
        "opening_narration_hook": "In Freshfit, wearing the same shirt twice is illegal—and style drones just shredded my dad's only work uniform!",
        "loophole_keywords": ["identical", "combination", "pin", "garment", "new"],
        "environments": ["house", "residential_street", "warehouse", "shop", "mansion"],
        "props": ["rule_sign", "table", "chair", "vault_door", "ledger"],
        "scores": StoryScore(8, 9, 8, 8, 9, 8, 9),
    },
    {
        "idea_id": "rule_of_no_running",
        "story_title": "The Town Where Running Makes You Age Faster",
        "town_name": "Slowbrook",
        "strange_rule": "Anyone caught moving faster than a slow stroll gets extra years added to their legal ID.",
        "rule_exact_wording": "Any footstep exceeding two miles per hour adds one year to the citizen's legal age record.",
        "rule_explanation": "Kids tiptoe to dodge school bells, soccer games are played in dramatic slow motion, and buses crawl at walking speed.",
        "consequences": "If your legal age hits 18 early, you are immediately kicked out of school and assigned night-shift factory duty.",
        "protagonist": "Max, a track star trapped in slow motion",
        "affected_person": "Max's older sister Chloe, who sprinted to catch a falling baby carriage and got aged to 18 overnight",
        "antagonist": "Warden Clockwork",
        "emotional_conflict": "Chloe gets pulled out of high school and locked inside the Clockwork Factory.",
        "hidden_secret": "Warden Clockwork rigs the sidewalk speed sensors to artificially spike whenever teens walk past so he gets free teenage workers.",
        "clever_loophole": "The rule explicitly penalizes 'any footstep exceeding two miles per hour'—wheels, skateboards, and sliding on socks involve zero footsteps!",
        "ending": "Max glides across town on roller-heels without taking a single footstep, intercepts Warden Clockwork's rigged sensor logs in the secret room, resets Chloe's legal age, and frees the teens.",
        "opening_narration_hook": "In Slowbrook, taking one fast step ages your legal ID by a whole year—and my sister just got aged straight into factory labor!",
        "loophole_keywords": ["footstep", "wheels", "speed", "age", "sensor"],
        "environments": ["school", "residential_street", "warehouse", "secret_room", "town_hall"],
        "props": ["rule_sign", "book", "ledger", "vault_door", "table"],
        "scores": StoryScore(9, 9, 9, 9, 8, 9, 9),
    },
    {
        "idea_id": "rule_of_matching_plates",
        "story_title": "The Town Where You Must Eat Exactly What Your Neighbor Eats",
        "town_name": "Copyplate",
        "strange_rule": "At 7 PM sharp, every house on a block must serve the exact same dinner or pay a feast fine.",
        "rule_exact_wording": "All households sharing a street must place the identical named dish on their dinner table at 7:00 PM.",
        "rule_explanation": "Every evening at 6:50 PM, neighbors frantically yell ingredients over backyard fences while picky kids groan at broccoli night.",
        "consequences": "One mismatched plate lets inspectors seize your kitchen appliances until you pay triple.",
        "protagonist": "Tessa, a 12-year-old aspiring chef",
        "affected_person": "Tessa's mom, who is allergic to the shellfish the rich block captain suddenly picked",
        "antagonist": "Block Captain Gruyere",
        "emotional_conflict": "Mom either eats food that makes her sick or loses her bakery kitchen tomorrow morning.",
        "hidden_secret": "Gruyere takes bribes from fancy caterers to pick impossible gourmet dishes on purpose so regular families forfeit their kitchens.",
        "clever_loophole": "The law requires placing the 'identical named dish' on the table—it never says you have to eat it, OR that a 'Chef's Surprise Bowl' cannot contain allergy-safe ingredients under the exact same dish name!",
        "ending": "Tessa convinces the whole street to declare tonight's official dish 'Rainbow Town Soup'—a legal umbrella name—exposes Gruyere's catering bribes, and saves Mom's kitchen.",
        "opening_narration_hook": "In Copyplate, eating something different from your neighbor at dinner is a crime—even if their dinner makes you sick!",
        "loophole_keywords": ["named dish", "table", "identical", "recipe", "kitchen"],
        "environments": ["kitchen", "residential_street", "house", "town_hall", "mansion"],
        "props": ["food_plate", "table", "chair", "rule_sign", "ledger"],
        "scores": StoryScore(8, 9, 8, 9, 8, 8, 9),
    },
    {
        "idea_id": "rule_of_borrowed_names",
        "story_title": "The Town Where Names Are Auctioned Every Monday",
        "town_name": "Titleton",
        "strange_rule": "Every Monday morning, nobody owns their own name—you have to rent it back from Town Hall.",
        "rule_exact_wording": "Legal property, bank accounts, and school seats belong strictly to the registered holder of the printed name.",
        "rule_explanation": "Kids walk around wearing 'Citizen #402' stickers until their parents bid enough tokens to buy their real name back.",
        "consequences": "If a bully outbids you for your name, they legally move into your house and claim your locker.",
        "protagonist": "Owen, a quiet puzzle solver",
        "affected_person": "Owen's older brother Liam, whose name was bought by the Mayor's spoiled son",
        "antagonist": "Mayor Auctioneer",
        "emotional_conflict": "The Mayor's son tries to evict Owen's family from their own house using Liam's stolen name tag.",
        "hidden_secret": "Mayor Auctioneer never registers his own name in the Monday auction pool, exempting his mansion illegally from the charter.",
        "clever_loophole": "The charter states every active resident's name enters the auction—since the Mayor is a resident whose name was never auctioned, his own unclaimed name is legally free for zero tokens!",
        "ending": "Owen walks up to the clerk, registers 'Mayor Auctioneer' for zero tokens, legally freezes the Mayor's mansion vault, returns everyone's names, and shuts down the auction.",
        "opening_narration_hook": "In Titleton, your own name goes up for auction every Monday—and a bully just bought my brother's house by buying his name!",
        "loophole_keywords": ["name", "auction", "registered", "zero tokens", "resident"],
        "environments": ["town_hall", "house", "school", "mansion", "secret_room"],
        "props": ["rule_sign", "pedestal", "ledger", "vault_door", "mailbox"],
        "scores": StoryScore(9, 10, 9, 8, 10, 8, 10),
    },
    {
        "idea_id": "rule_of_loudest_wins",
        "story_title": "The Town Where Only Silence Is Illegal",
        "town_name": "Boomville",
        "strange_rule": "If your house drops below 50 decibels for ten seconds, sirens blare and your roof gets fined.",
        "rule_exact_wording": "Every occupied building must emit continuous audible sound above fifty decibels inside its walls.",
        "rule_explanation": "People sleep beside rattling washing machines, kids bang spoons on pots during math class, and libraries are rock concerts.",
        "consequences": "Fall asleep in peace and quiet, and Sound Inspectors confiscate your furniture.",
        "protagonist": "Ruby, an exhausted kid who builds gadgets",
        "affected_person": "Ruby's baby sister, who cannot sleep through the nonstop racket",
        "antagonist": "Director Decibel",
        "emotional_conflict": "When Ruby's family turns off the clattering fan so the baby can nap, inspectors tag their house for furniture seizure.",
        "hidden_secret": "Director Decibel secretly installs soundproof foam in his own mansion while owning stock in the town's earplug and siren factories.",
        "clever_loophole": "The law requires sound above fifty decibels *inside* the building measured at the wall—not near the baby's crib! A small acoustic box pressed right against the meter vibrates at 55 decibels while noise-canceling cardboard baffles keep the crib dead silent.",
        "ending": "Ruby builds a tiny rattling meter-box at the front wall, exposes Director Decibel's illegal soundproof mansion live on town speakers, and restores quiet hours.",
        "opening_narration_hook": "In Boomville, peace and quiet is against the law—if your house goes silent for ten seconds, they take your furniture!",
        "loophole_keywords": ["decibels", "wall", "inside", "meter", "silent"],
        "environments": ["house", "residential_street", "mansion", "town_hall", "secret_room"],
        "props": ["rule_sign", "bed", "microphone", "ledger", "table"],
        "scores": StoryScore(9, 9, 8, 9, 9, 8, 9),
    },
]


def generate_town_rule_ideas(
    count: int = 10,
    theme: str | None = None,
    seed: int | None = None,
) -> list[StoryIdea]:
    """Generate, score, and rank 10 original town-rule story ideas."""
    pool = [dict(item) for item in _IDEA_CATALOG]
    if seed is not None:
        rng = random.Random(seed)
        rng.shuffle(pool)

    ideas = [StoryIdea(**item) for item in pool[:count]]

    if theme:
        needle = theme.strip().lower()
        ideas.sort(
            key=lambda idea: (
                needle in (idea.story_title + " " + idea.strange_rule + " " + idea.rule_explanation).lower(),
                idea.scores.total_score if idea.scores else 0,
            ),
            reverse=True,
        )
    else:
        ideas.sort(
            key=lambda idea: (
                idea.scores.total_score if idea.scores else 0,
                idea.scores.loophole_creativity if idea.scores else 0,
                idea.scores.hook_strength if idea.scores else 0,
            ),
            reverse=True,
        )

    for idx, idea in enumerate(ideas, start=1):
        idea.rank = idx
        idea.recommended = idx == 1

    return ideas


def format_ideas_markdown(ideas: list[StoryIdea]) -> str:
    """Format ranked 10 ideas with Top 3 summary and #1 recommendation."""
    lines = ["# Town-Rule Story Ideas (Ranked)", ""]
    top_three = ideas[:3]
    lines.append("## Top 3 Ranked Ideas")
    for idea in top_three:
        score = idea.scores.total_score if idea.scores else 0
        avg = idea.scores.average_score if idea.scores else 0
        tag = " **(RECOMMENDED #1)**" if idea.recommended else ""
        lines.append(
            f"{idea.rank}. **{idea.story_title}** ({idea.town_name}) — Score: `{score}/70` (avg `{avg}/10`){tag}"
        )
    lines.extend(["", "---", ""])

    for idea in ideas:
        s = idea.scores
        lines.extend([
            f"## #{idea.rank}: {idea.story_title}",
            f"- **Town Name:** {idea.town_name}",
            f"- **Strange Rule:** {idea.strange_rule}",
            f"- **Exact Rule Wording:** \"{idea.rule_exact_wording}\"",
            f"- **Explanation:** {idea.rule_explanation}",
            f"- **Consequences:** {idea.consequences}",
            f"- **Protagonist:** {idea.protagonist}",
            f"- **Emotional Conflict:** {idea.emotional_conflict}",
            f"- **Hidden Secret:** {idea.hidden_secret}",
            f"- **Clever Loophole:** {idea.clever_loophole}",
            f"- **Ending:** {idea.ending}",
            f"- **Opening Narration Hook:** \"{idea.opening_narration_hook}\"",
        ])
        if s:
            lines.append(
                "- **Scores (1–10):** "
                f"Hook `{s.hook_strength}`, Originality `{s.originality}`, Curiosity `{s.curiosity}`, "
                f"Emotional `{s.emotional_impact}`, Loophole `{s.loophole_creativity}`, "
                f"Visual `{s.visual_potential}`, Ending `{s.ending_satisfaction}` "
                f"-> **Total `{s.total_score}/70`**"
            )
        lines.append("")

    lines.append("> **Waiting for your selection:** Pick an idea number (1–10) before running script & preview production.")
    return "\n".join(lines)


def save_ideas_batch(ideas: list[StoryIdea], json_path: Path) -> Path:
    """Persist ranked ideas batch to JSON and Markdown."""
    json_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"ideas": [idea.to_dict() for idea in ideas]}
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    md_path = json_path.with_suffix(".md")
    md_path.write_text(format_ideas_markdown(ideas), encoding="utf-8")
    return json_path


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug[:48] or "town_story"


def approve_idea(ideas_json_path: Path, pick: int, stories_dir: Path) -> tuple[str, Path]:
    """Approve one selected idea (1-based rank) and store it under stories/<story_id>/."""
    raw = json.loads(ideas_json_path.read_text(encoding="utf-8"))
    items = raw.get("ideas", [])
    if pick < 1 or pick > len(items):
        raise ValueError(f"Pick must be between 1 and {len(items)}, got {pick}")

    idea = StoryIdea.from_dict(items[pick - 1])
    story_id = _slugify(f"{idea.town_name}_{idea.idea_id}")
    story_folder = stories_dir / story_id
    story_folder.mkdir(parents=True, exist_ok=True)

    approved_payload = {
        "story_id": story_id,
        "approved": True,
        "idea": idea.to_dict(),
    }
    idea_file = story_folder / "approved_idea.json"
    idea_file.write_text(json.dumps(approved_payload, indent=2), encoding="utf-8")
    return story_id, idea_file
