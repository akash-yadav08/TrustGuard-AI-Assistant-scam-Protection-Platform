"""Rule-based detection of common scam patterns in message text.

These are transparent heuristics, not a trained model. Each rule yields at most one
Signal containing the matched snippet as evidence. Matches preceded by a negation
("do NOT share your OTP") are ignored so genuine bank warnings are not flagged.
"""
import re
from dataclasses import dataclass

from app.ai.signals import Signal

_NEGATIONS = re.compile(r"(do not|don't|dont|never|not to|won't|will not|nobody will|no one will)\s*$", re.I)


@dataclass(frozen=True)
class Rule:
    id: str
    label: str
    weight: float
    detail: str
    pattern: re.Pattern
    negatable: bool = False


def _r(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.I | re.S)


RULES: list[Rule] = [
    Rule("otp_request", "Asks for an OTP, PIN or CVV", 0.45,
         "Legitimate organisations never ask you to share one-time codes or PINs.",
         _r(r"\b(share|send|provide|tell|give|enter|confirm|forward|read out|reply with)\b.{0,40}\b(otp|one[- ]time (password|code|pin)|pin|cvv|cvc)\b"),
         negatable=True),
    Rule("credentials_request", "Asks for passwords or card/bank details", 0.45,
         "Requests to 'verify' or 'update' credentials or card numbers are a classic phishing tactic.",
         _r(r"\b(share|send|provide|enter|confirm|update|verify|submit)\b.{0,40}\b(password|passcode|net ?banking|card (number|details)|account (number|details)|login (details|credentials)|aadhaar|ssn)\b"),
         negatable=True),
    Rule("urgency", "Creates artificial urgency", 0.2,
         "Pressure to act immediately is used to stop you from thinking or checking.",
         _r(r"\b(urgent(ly)?|immediately|right away|act now|last chance|final (notice|warning|reminder)|within \d+\s*(hours?|hrs?|minutes?|mins?)|expires? (today|soon|tonight)|asap)\b")),
    Rule("account_threat", "Threatens account/service suspension", 0.3,
         "Scammers claim your account, card or SIM will be blocked unless you act.",
         _r(r"\b(account|a/c|card|sim|number|service|wallet|upi)\b.{0,40}\b(blocked|suspended|closed|deactivated|disabled|locked|terminated|frozen)\b")),
    Rule("kyc_scam", "Mentions KYC update/verification", 0.3,
         "Fake 'KYC pending/expired' messages are widely used to steal banking details.",
         _r(r"\bkyc\b.{0,60}\b(update|expired?|pending|verify|verification|incomplete|failed)\b|\b(update|complete|verify)\b.{0,30}\bkyc\b")),
    Rule("prize_scam", "Claims you won a prize or reward", 0.3,
         "Unexpected lottery, prize or reward claims are a common advance-fee tactic.",
         _r(r"\b(you (have )?won|lucky draw|lottery|congratulations.{0,40}(won|selected|chosen)|claim your (prize|reward|gift)|reward points? (expire|will expire))\b")),
    Rule("job_fee", "Asks for a fee in a job/internship offer", 0.45,
         "Real employers do not charge registration, training or security deposits.",
         _r(r"\b(registration|training|security|processing|joining|kit|onboarding|refundable|verification)\s*(fee|fees|deposit|charges?|amount)\b")),
    Rule("job_too_good", "Unrealistic work-from-home / easy-income offer", 0.3,
         "Offers of high pay for simple tasks (typing, liking videos, 'task based' work) are a frequent scam pattern.",
         _r(r"\b(work from home|part[- ]time job|no experience (needed|required)|typing job|task[- ]based|like (and|&) (subscribe|share)|earn\s*(up to\s*)?[\$₹€£]?\s*\d[\d,]*\s*(per|/|a)\s*(day|daily|week|weekly|hour))\b")),
    Rule("payment_request", "Requests payment via hard-to-reverse methods", 0.35,
         "Gift cards, crypto, wire transfers and UPI 'collect' requests are hard to recover once sent.",
         _r(r"\b(gift ?cards?|bitcoin|usdt|crypto(currency)?|western union|wire transfer|moneygram)\b|\b(accept|approve)\b.{0,20}\b(collect|payment) request\b|\b(pay|transfer|send|deposit)\b.{0,40}\b(upi|gpay|google pay|phonepe|paytm)\b")),
    Rule("authority_threat", "Impersonates authority and threatens legal action", 0.4,
         "'Digital arrest', customs/parcel or tax-department threats are used to scare victims into paying.",
         _r(r"\b(police|cbi|customs|income tax|rbi|narcotics|cyber ?crime|courier|fedex|dhl)\b.{0,60}\b(arrest|warrant|legal action|case (has been )?(filed|registered)|illegal|seized|fine|penalty)\b|\bdigital arrest\b")),
    Rule("remote_access", "Asks you to install remote-access software", 0.5,
         "Screen-sharing apps give scammers control of your device and banking apps.",
         _r(r"\b(anydesk|teamviewer|quick ?support|ultraviewer|screen ?share|remote access)\b")),
    Rule("secrecy", "Asks you to keep it secret", 0.25,
         "Scammers isolate victims so family or the bank cannot warn them.",
         _r(r"\b(don'?t|do not|never)\s+(tell|share|inform|discuss)\b.{0,30}\b(anyone|anybody|family|bank|friends)\b|\bkeep (this|it) (secret|confidential)\b")),
    Rule("guaranteed_returns", "Promises guaranteed or risk-free returns", 0.35,
         "No legitimate investment guarantees profit.",
         _r(r"\b(guaranteed (returns?|profits?)|100% (profit|returns?|guaranteed)|risk[- ]free|double your (money|investment)|assured returns?)\b")),
    Rule("investment_group", "Pushes a trading/crypto investment group", 0.3,
         "Invitations to 'signals' or investment groups often precede pig-butchering or pump-and-dump scams.",
         _r(r"\b(forex|crypto|bitcoin|stock|trading)\b.{0,50}\b(signals?|profits?|returns?|investment group|vip group)\b")),
    Rule("family_emergency", "'Family member on a new number' pattern", 0.3,
         "Impersonating a relative in trouble is used to extract quick payments.",
         _r(r"\b(hi|hello)\s+(mum|mom|dad|papa|mummy)\b|\bthis is my new number\b|\bi lost my phone\b.{0,40}\b(send|transfer|pay)\b")),
    Rule("refund_claim", "Unexpected refund / subsidy claim", 0.25,
         "Fake tax-refund and subsidy messages push you to a phishing page.",
         _r(r"\b(refund|subsidy|scholarship|cashback)\b.{0,50}\b(claim|click|apply|link|credited)\b")),
    Rule("move_to_chat", "Moves the conversation to WhatsApp/Telegram", 0.2,
         "Recruiters and 'support agents' who push you to private chat apps avoid platform safeguards.",
         _r(r"\b(contact|message|text|ping|join)\b.{0,30}\b(on|via|at)\s*(whatsapp|telegram|signal)\b")),
]


def _is_negated(text: str, start: int) -> bool:
    return bool(_NEGATIONS.search(text[max(0, start - 25):start]))


def analyze_message_text(text: str) -> list[Signal]:
    signals: list[Signal] = []
    for rule in RULES:
        for m in rule.pattern.finditer(text):
            if rule.negatable and _is_negated(text, m.start()):
                continue
            snippet = re.sub(r"\s+", " ", m.group(0)).strip()
            signals.append(Signal(rule.id, rule.label, rule.weight, f'{rule.detail} Matched: "{snippet[:90]}"'))
            break

    letters = [c for c in text if c.isalpha()]
    if len(letters) > 40 and sum(c.isupper() for c in letters) / len(letters) > 0.5:
        signals.append(Signal("shouting", "Excessive capital letters", 0.08,
                              "Heavy use of capitals is common in pressure messages."))
    if text.count("!") >= 4:
        signals.append(Signal("exclamations", "Excessive exclamation marks", 0.06,
                              "Many exclamation marks are typical of bulk scam messages."))
    return signals
