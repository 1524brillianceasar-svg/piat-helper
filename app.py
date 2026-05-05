from flask import Flask, render_template, request, jsonify
import itertools

app = Flask(__name__)

# --- PIAT LOGIC ENGINE ---
RANK_MAP = {r: i for i, r in enumerate('2 3 4 5 6 7 8 9 10 J Q K A'.split(), 2)}
INV_RANK_MAP = {v: k for k, v in RANK_MAP.items()}

class Card:
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit
    def __repr__(self):
        return f"{INV_RANK_MAP[self.rank]}{self.suit.upper()}"

def get_score(cards, is_front=False):
    ranks = sorted([c.rank for c in cards], reverse=True)
    suits = [c.suit for c in cards]
    counts = {r: ranks.count(r) for r in set(ranks)}
    sc = sorted(counts.items(), key=lambda x: (x[1], x[0]), reverse=True)
    
    is_f = len(set(suits)) == 1 and not is_front
    is_s = False
    if not is_front and len(ranks) == 5:
        if len(set(ranks)) == 5 and (max(ranks)-min(ranks) == 4):
            is_s = True
        elif set(ranks) == {14, 2, 3, 4, 5}: # Ace-low straight
            is_s, ranks = True, [5, 4, 3, 2, 1]

    # Hand Rankings (9: Royal Flush -> 0: High Card)
    if is_f and is_s and ranks[0] == 14: return (9, ranks)
    if is_f and is_s: return (8, ranks)
    if sc[0][1] == 4: return (7, [sc[0][0]] + [r for r in ranks if r != sc[0][0]])
    if len(sc) > 1 and sc[0][1] == 3 and sc[1][1] == 2: return (6, [sc[0][0], sc[1][0]])
    if is_f: return (5, ranks)
    if is_s: return (4, ranks)
    if sc[0][1] == 3: return (3, [sc[0][0]] + [r for r in ranks if r != sc[0][0]])
    if len(sc) > 1 and sc[0][1] == 2 and sc[1][1] == 2: return (2, [sc[0][0], sc[1][0]] + [r for r in ranks if r not in [sc[0][0], sc[1][0]]])
    if sc[0][1] == 2: return (1, [sc[0][0]] + [r for r in ranks if r != sc[0][0]])
    return (0, ranks)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/solve', methods=['POST'])
def solve():
    data = request.json['cards']
    deck = [Card(RANK_MAP[c['rank']], c['suit']) for c in data]
    
    best, max_v = None, ((-1,), (-1,), (-1,))
    
    for back in itertools.combinations(deck, 5):
        rem, b_s = [c for c in deck if c not in back], get_score(back)
        for mid in itertools.combinations(rem, 5):
            front = [c for c in rem if c not in mid]
            m_s, f_s = get_score(mid), get_score(front, True)
            
            if b_s >= m_s >= f_s:
                # Prioritize Front strength to move high kickers up
                current_score = (f_s, m_s, b_s)
                if current_score > max_v:
                    max_v, best = current_score, (front, mid, back)
    
    if best:
        return jsonify({
            "top": [str(c) for c in best[0]],
            "mid": [str(c) for c in best[1]],
            "bot": [str(c) for c in best[2]]
        })
    return jsonify({"error": "No valid arrangement (Sunog risk)!"})

if __name__ == '__main__':
    app.run()