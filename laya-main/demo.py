"""Interactive demo to test Laya decision engine with real inputs and outputs."""
import time
import laya

def run_test():
    print("=" * 60)
    print("🚀 Loading Laya Model on Apple Silicon (MPS / Mac GPU)...")
    print("=" * 60)
    
    t0 = time.time()
    # Uses the locally cached typed-decisions checkpoint
    model = laya.load("convaiinnovations/laya", subfolder="typed-decisions")
    print(f"✅ Model loaded in {time.time() - t0:.2f}s on device: {model.device}\n")

    # Define standard decision questions
    questions = {
        "department": {
            "type": "choice",
            "instructions": "Which department should handle this ticket?",
            "criteria": {
                "billing": "invoices, payments, refunds, subscription charges",
                "technical_support": "bugs, server errors, crashes, login issues",
                "sales": "new licenses, enterprise plan pricing, sales quote"
            }
        },
        "is_refund_needed": {
            "type": "noul",
            "instructions": "Does the user explicitly demand or need a refund?"
        },
        "urgency_level": {
            "type": "score",
            "instructions": "How critical or urgent is this situation? (0: low, 1: medium, 2: critical/blocking)",
            "criteria": ["routine inquiry", "soon / priority", "system down or blocking issue"]
        }
    }

    # Sample test cases
    sample_inputs = [
        {
            "name": "Case 1: Billing & Refund Issue",
            "state": {
                "subject": "Overcharged on March bill",
                "body": "Hi team, I was charged twice for invoice #9021. Please refund the duplicate amount immediately."
            }
        },
        {
            "name": "Case 2: Critical Technical Outage",
            "state": {
                "subject": "Production Database Crash Error 500",
                "body": "Our production server is completely down! None of our users can log in, error 500 everywhere. Please fix this ASAP!"
            }
        },
        {
            "name": "Case 3: Sales / Enterprise Pricing",
            "state": {
                "subject": "Enterprise tier inquiry for 500 seats",
                "body": "Hello, our company is interested in purchasing 500 enterprise seats. Can we schedule a demo call to discuss custom volume pricing?"
            }
        }
    ]

    for case in sample_inputs:
        print("-" * 60)
        print(f"📩 INPUT: {case['name']}")
        print(f"   Subject : {case['state']['subject']}")
        print(f"   Body    : {case['state']['body']}")
        print("-" * 60)

        t_start = time.time()
        res = model.predict(case['state'], questions)
        t_taken = (time.time() - t_start) * 1000

        print(f"🎯 OUTPUT (Evaluated in {t_taken:.1f}ms):")
        ans = res["answers"]
        print(f"   ➔ Department   : {ans['department']['choice'].upper()} (Confidence: {ans['department']['confidence']:.1%})")
        print(f"   ➔ Refund Needed: {'YES' if ans['is_refund_needed']['noul'] > 0.5 else 'NO'} (Probability: {ans['is_refund_needed']['noul']:.1%})")
        print(f"   ➔ Urgency Score: {ans['urgency_level']['score']:.2f} / 2.00\n")

if __name__ == "__main__":
    run_test()
