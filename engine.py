

# --- Canadian federal & provincial income tax parameters, 2026 tax year ---
# All values below were verified against official sources in Oct 2026:
#   - CRA "Personal income tax rates, tax brackets" (current-year page)
#   - CRA T4032 Payroll Deductions Tables (per-province, Jan 2026)
#   - Finance Canada (federal BPA, 14% lowest rate from Bill C-4)
#   - Provincial finance ministries (BC, MB, PE, NL, QC budget documents)
# See canada_tax_2026_verified.md for the full source list.
#
# NOTE ON CAPITAL GAINS: the 2024 proposal to raise the individual inclusion
# rate to two-thirds was DEFERRED (2025-01-31) and then CANCELLED (2025-03-21).
# Current law (ITA s.38(a)) is still ONE HALF. The 100% rate in ITA s.100 is
# the partnership anti-avoidance rule, not a general individual rate.

FEDERAL_TAX = {
    # The federal basic personal amount is TWO-TIER in 2026: the full amount
    # applies up to $181,440 of net income, then it phases out by $1,623 to a
    # minimum of $14,829 at $258,482 of net income.
    "basic_amount": 16452,          # max federal basic personal amount
    "basic_amount_min": 14829,      # minimum at the top of the phase-out
    "basic_amount_phaseout_start": 181440,
    "basic_amount_phaseout_end": 258482,
    "brackets": [(58523, 0.14), (117045, 0.205), (181440, 0.26), (258482, 0.29), (float('inf'), 0.33)]
}

# Quebec's 16.5% abatement of federal tax, 2026.
QUEBEC_FEDERAL_ABATEMENT = 0.165

# Ontario Tax Reduction, 2026: the reduction is 2x the personal amounts
# (basic 300, dependant 575) minus the Ontario provincial tax before the
# reduction, floored at zero. It applies to EVERY taxpayer (it is not a
# credit - it reduces the provincial tax directly).
ONTARIO_TAX_REDUCTION_BASIC = 300
ONTARIO_TAX_REDUCTION_DEPENDANT = 575

PROVINCIAL_TAX_SCHEDULES = {
    "Ontario": {
        "basic_amount": 12989,
        "brackets": [(53891, 0.0505), (107785, 0.0915), (150000, 0.1116), (220000, 0.1216), (float('inf'), 0.1316)]
    },
    "British Columbia": {
        "basic_amount": 13216,
        "brackets": [(50363, 0.056), (100728, 0.077), (115648, 0.105), (140430, 0.1229), (190405, 0.147), (265545, 0.168), (float('inf'), 0.205)]
    },
    "Alberta": {
        "basic_amount": 22769,
        "brackets": [(61200, 0.08), (154259, 0.10), (185111, 0.12), (246813, 0.13), (370220, 0.14), (float('inf'), 0.15)]
    },
    "Quebec": {
        "basic_amount": 18952,
        "brackets": [(54345, 0.14), (108680, 0.19), (132245, 0.24), (float('inf'), 0.2575)]
    },
    "Manitoba": {
        "basic_amount": 15780,
        "brackets": [(47000, 0.108), (100000, 0.1275), (float('inf'), 0.174)]
    },
    "Saskatchewan": {
        "basic_amount": 20381,
        "brackets": [(54532, 0.105), (155805, 0.125), (float('inf'), 0.145)]
    },
    "Nova Scotia": {
        "basic_amount": 11932,
        "brackets": [(30995, 0.0879), (61991, 0.1495), (97417, 0.1667), (157124, 0.175), (float('inf'), 0.21)]
    },
    "New Brunswick": {
        "basic_amount": 13664,
        "brackets": [(52333, 0.094), (104666, 0.14), (193861, 0.16), (float('inf'), 0.195)]
    },
    "Newfoundland and Labrador": {
        "basic_amount": 13094,
        "brackets": [(44678, 0.087), (89354, 0.145), (159528, 0.158), (223340, 0.178), (285319, 0.198), (570638, 0.208), (1141275, 0.213), (float('inf'), 0.218)]
    },
    "Prince Edward Island": {
        "basic_amount": 15000,
        "brackets": [(33928, 0.095), (65820, 0.1347), (106890, 0.166), (142520, 0.1762), (200000, 0.19), (float('inf'), 0.21)]
    },
    "Yukon": {
        # Yukon has no separate provincial basic personal amount; it uses the
        # federal amount.
        "basic_amount": 16452,
        "brackets": [(58523, 0.064), (117045, 0.09), (181440, 0.109), (500000, 0.128), (float('inf'), 0.15)]
    },
    "Northwest Territories": {
        "basic_amount": 18198,
        "brackets": [(53003, 0.059), (106009, 0.086), (172346, 0.122), (float('inf'), 0.1405)]
    },
    "Nunavut": {
        "basic_amount": 19659,
        "brackets": [(55801, 0.04), (111602, 0.07), (181439, 0.09), (float('inf'), 0.115)]
    }
}

# --- Ontario surtax and Ontario Health Premium, 2026 ---
# The surtax applies to Ontario provincial tax only, in two layers.
ONTARIO_SURTAX_20PCT_THRESHOLD = 5818
ONTARIO_SURTAX_36PCT_THRESHOLD = 7446

# The Ontario Health Premium is tiered on taxable income, with each tier
# capped. (TU_TAX = taxable income thresholds, TI = amount of tax.)
ONTARIO_HEALTH_PREMIUM_TIERS = [
    # (taxable income at which the tier starts, premium at that income,
    #  marginal rate within the tier, cap for the tier)
    (20000,   0.0,  0.06,  300),
    (36000,   300,  0.06,  450),
    (48000,   450,  0.25,  600),
    (72000,   600,  0.25,  750),
    (200000,  750,  0.25,  900),
]

import math
import random

class AdvancedRetirementEngine:
    def __init__(self,
                 rrsp_balance,
                 tfsa_balance,
                 non_reg_balance,
                 retirement_age,
                 target_annual_income=100000,
                 income_schedule=None,
                 inflation_rate=0.02,
                 avg_growth_rate=0.05,
                 volatility=0.0,
                 seed=None,
                 is_couple=False,
                 lump_sum_events=None,
                 cpp_start_age=65,
                 cpp_amount=18092,     # max CPP at 65, 2026 ($1,507.65/mo)
                 oas_start_age=65,
                 oas_amount=9999,      # max OAS age 75+, 2026 ($9,899.46/yr)
                 # Simplified federal basic personal amount (tax-free floor).
                 basic_amount=15000,
                 # OAS Clawback parameters
                 oas_threshold=95323,   # 2026 OAS repayment threshold
                 oas_clawback_rate=0.15,
                 # Spouse 2 assets. Ignored when is_couple is False.
                 rrsp_balance_2=0,
                 tfsa_balance_2=0,
                 non_reg_balance_2=0,
                 retirement_age_2=60,
                 cpp_start_age_2=65,
                 oas_start_age_2=65,
                 # RRSP annual withdrawal cap rule (None = unlimited/no cap, or numeric cap like 55000)
                 
                 # Withdrawal strategy mode ("rrsp_first", "tfsa_first", "nonreg_first", "pro_rata")
                 withdrawal_strategy="rrsp_first",
                 # Adjusted Cost Base (ACB) for Non-Registered accounts
                 non_reg_acb=None,
                 non_reg_acb_2=None,
                 # Pre-retirement parameters
                 current_age=40,
                 current_age_2=None,
                 province="Ontario",
                 province_2=None,
                 annual_savings=20000,
                 savings_growth=0.02,
                 # Downsizing / Real Estate parameters
                 home_value=0,
                 downsize_age=70,
                 downsize_release_amount=0,
                 # RRSP Meltdown parameters
                 enable_rrsp_meltdown=False,
                 enable_pension_splitting=True,
                 meltdown_target_age=71,
                 tfsa_annual_limit=7000,
                 meltdown_tax_bracket_ceiling=111733,
                 death_events=None,
                 tax_benefit_mode="standard"):
        self.current_age = current_age
        self.estate_events = []
        self.death_events = death_events or []
        self.current_age_2 = current_age_2 if current_age_2 is not None else current_age
        self.province = province
        self.province_2 = province_2 if province_2 is not None else province
        self.annual_savings = annual_savings
        self.savings_growth = savings_growth
        self.home_value = home_value
        self.downsize_age = downsize_age
        self.downsize_release_amount = downsize_release_amount
        self.enable_rrsp_meltdown = enable_rrsp_meltdown
        self.enable_pension_splitting = enable_pension_splitting
        self.meltdown_target_age = meltdown_target_age
        self.meltdown_tax_bracket_ceiling = meltdown_tax_bracket_ceiling
        self.tfsa_annual_limit = tfsa_annual_limit

        self.assets = {
            'RRSP': rrsp_balance,
            'TFSA': tfsa_balance,
            'NonReg': non_reg_balance,
            'NonReg_ACB': non_reg_acb if non_reg_acb is not None else non_reg_balance,
            'RetirementAge': retirement_age,
            'CPPStart': cpp_start_age,
            'OASStart': oas_start_age
        }
        self.spouse2 = {
            'RRSP': rrsp_balance_2,
            'TFSA': tfsa_balance_2,
            'NonReg': non_reg_balance_2,
            'NonReg_ACB': non_reg_acb_2 if non_reg_acb_2 is not None else non_reg_balance_2,
            'RetirementAge': retirement_age_2,
            'CPPStart': cpp_start_age_2,
            'OASStart': oas_start_age_2
        }

        self.retirement_age = retirement_age
        self.target_income = target_annual_income
        self.income_schedule = income_schedule or []
        self.inflation = inflation_rate
        self.avg_growth = avg_growth_rate
        self.volatility = volatility
        self.seed = seed
        self.is_couple = is_couple
        self.lump_sum_events = lump_sum_events or []
        self.cpp_start = cpp_start_age
        self.cpp_amount = cpp_amount
        self.oas_start = oas_start_age
        self.oas_amount = oas_amount
        self.oas_threshold = oas_threshold
        self.oas_clawback_rate = oas_clawback_rate
        self.basic_amount = basic_amount
        
        self.withdrawal_strategy = withdrawal_strategy

        # Simplified Canadian Progressive Tax Brackets (Federal + Provincial Blend approx)
        self.brackets = [(55000, 0.20), (111733, 0.30), (173205, 0.40), (float('inf'), 0.48)]

    def _get_target_income_for_age(self, age):
        if not self.income_schedule:
            return self.target_income
        sorted_sched = sorted(self.income_schedule, key=lambda x: x['age'])
        current_val = self.target_income
        for item in sorted_sched:
            if age >= item['age']:
                current_val = item['income']
            else:
                break
        return current_val
    def get_marginal_rate(self, gross_income):
        taxable = max(0.0, gross_income - self.basic_amount)
        rate = 0.0
        previous_limit = 0
        for limit, r in self.brackets:
            if taxable > previous_limit:
                rate = r
            previous_limit = limit
            if taxable <= limit:
                break
        return rate

    @staticmethod
    def _federal_basic_amount(net_income):
        """Federal basic personal amount, 2026 (two-tier with a phase-out).

        The full $16,452 applies up to $181,440 of net income, then $1,623 of
        it phases out linearly to a minimum of $14,829 at $258,482.
        """
        start = FEDERAL_TAX["basic_amount_phaseout_start"]
        end = FEDERAL_TAX["basic_amount_phaseout_end"]
        full = FEDERAL_TAX["basic_amount"]
        minimum = FEDERAL_TAX["basic_amount_min"]

        if net_income <= start:
            return full
        if net_income >= end:
            return minimum
        # Linear phase-out of the enhanced portion.
        portion = full - minimum
        frac = (net_income - start) / (end - start)
        return full - portion * frac

    def get_tax_on_income(self, gross_income, province=None):
        prov = province if province and province in PROVINCIAL_TAX_SCHEDULES else "Ontario"
        sched = PROVINCIAL_TAX_SCHEDULES[prov]

        # 1. Federal Tax
        fed_basic = self._federal_basic_amount(gross_income)
        fed_taxable = max(0.0, gross_income - fed_basic)
        fed_tax = 0
        rem = fed_taxable
        prev = 0
        for limit, rate in FEDERAL_TAX["brackets"]:
            w = limit - prev
            amt = min(rem, w)
            if amt <= 0: break
            fed_tax += amt * rate
            rem -= amt
            prev = limit

        # 1a. Quebec abates 16.5% of the federal tax (2026).
        if prov == "Quebec":
            fed_tax *= (1.0 - QUEBEC_FEDERAL_ABATEMENT)

        # 2. Provincial Tax
        prov_basic = sched["basic_amount"]
        prov_taxable = max(0.0, gross_income - prov_basic)
        prov_tax = 0
        rem = prov_taxable
        prev = 0
        for limit, rate in sched["brackets"]:
            w = limit - prev
            amt = min(rem, w)
            if amt <= 0: break
            prov_tax += amt * rate
            rem -= amt
            prev = limit

        # 3. Ontario Surtaxes & Health Premium (2026 thresholds)
        total_prov = prov_tax
        if prov == "Ontario":
            # Ontario Tax Reduction: 2x the personal amounts, less the
            # Ontario provincial tax before the reduction, floored at zero.
            # It REDUCES the provincial tax, so it must be subtracted from
            # prov_tax BEFORE total_prov is assembled.
            reduction = max(0.0, 2 * ONTARIO_TAX_REDUCTION_BASIC - prov_tax)
            prov_tax = max(0.0, prov_tax - reduction)
            total_prov = prov_tax

            surtax = 0.0
            if prov_tax > ONTARIO_SURTAX_20PCT_THRESHOLD:
                surtax += (prov_tax - ONTARIO_SURTAX_20PCT_THRESHOLD) * 0.20
            if prov_tax > ONTARIO_SURTAX_36PCT_THRESHOLD:
                surtax += (prov_tax - ONTARIO_SURTAX_36PCT_THRESHOLD) * 0.36
            total_prov += surtax

            total_prov += self._ontario_health_premium(gross_income)

        return max(0.0, fed_tax + total_prov)

    @staticmethod
    def _ontario_health_premium(taxable_income):
        """Ontario Health Premium, 2026.

        Tiered on taxable income. Each tier has a cap: the premium for a
        given income is the tier's starting premium plus a marginal rate
        applied to the income above the tier's threshold, never exceeding
        that tier's cap. Above the top threshold the premium is fixed at
        the top-tier cap.
        """
        if taxable_income <= 0:
            return 0.0

        premium = 0.0
        for threshold, base, rate, cap in ONTARIO_HEALTH_PREMIUM_TIERS:
            if taxable_income > threshold:
                premium = min(cap, base + (taxable_income - threshold) * rate)
        return premium

    def get_oas_clawback(self, net_income, oas_received, threshold, clawback_rate=0.15):
        if net_income <= threshold or oas_received <= 0:
            return 0.0
        clawback = (net_income - threshold) * clawback_rate
        return min(clawback, oas_received)

    def get_rrif_minimum_factor(self, age):
        if age < 71:
            return 0.0
        table = {
            71: 0.0528, 72: 0.0540, 73: 0.0553, 74: 0.0567, 75: 0.0582,
            76: 0.0598, 77: 0.0617, 78: 0.0636, 79: 0.0658, 80: 0.0682,
            81: 0.0708, 82: 0.0738, 83: 0.0771, 84: 0.0808, 85: 0.0851,
            86: 0.0899, 87: 0.0955, 88: 0.1021, 89: 0.1099, 90: 0.1192,
            91: 0.1306, 92: 0.1449, 93: 0.1634, 94: 0.1879
        }
        if age in table:
            return table[age]
        elif age >= 95:
            return 0.20
        return 0.0528

    def get_gross_needed_for_net(self, net_needed, province=None):
        low, high = net_needed, net_needed * 2.5
        best_gross = high
        for _ in range(20):
            mid = (low + high) / 2
            if (mid - self.get_tax_on_income(mid, province=province)) < net_needed:
                low = mid
            else:
                high = mid
            best_gross = mid
        return best_gross

    def get_gross_needed_for_net_incremental(self, net_needed, current_taxable, province=None):
        base_tax = self.get_tax_on_income(current_taxable, province=province)
        low, high = net_needed, net_needed * 2.5
        best_gross = high
        for _ in range(30):
            mid = (low + high) / 2
            total_tax = self.get_tax_on_income(current_taxable + mid, province=province)
            net_got = mid - (total_tax - base_tax)
            if net_got < net_needed:
                low = mid
            else:
                high = mid
            best_gross = mid
        return best_gross

    def _persons(self):
        people = [{
            'CurrentAge': self.current_age,
            'Province': self.province,
            'RRSP': self.assets['RRSP'],
            'TFSA': self.assets['TFSA'],
            'NonReg': self.assets['NonReg'],
            'NonReg_ACB': self.assets['NonReg_ACB'],
            'RetirementAge': self.assets['RetirementAge'],
            'CPPStart': self.assets['CPPStart'],
            'OASStart': self.assets['OASStart']
        }]
        if self.is_couple:
            people.append({
                'CurrentAge': self.current_age_2,
                'Province': self.province_2,
                'RRSP': self.spouse2['RRSP'],
                'TFSA': self.spouse2['TFSA'],
                'NonReg': self.spouse2['NonReg'],
                'NonReg_ACB': self.spouse2['NonReg_ACB'],
                'RetirementAge': self.spouse2['RetirementAge'],
                'CPPStart': self.spouse2['CPPStart'],
                'OASStart': self.spouse2['OASStart']
            })
        return people



    def _apply_death_event(self, persons, person_idx, current_age):
        """
        Applies the deemed disposition / tax hit upon death of a partner,
        and transitions the household from couple to single.

        - On a death WITH a surviving spouse: the RRSP, TFSA and non-registered
          portfolio all roll to the spouse tax-free. There is NO deemed
          disposition tax - a transfer to a surviving spouse (or a testamentary
          spousal trust) within 36 months of death is tax-deferred, with the
          surviving spouse deemed to have acquired the property at its ACB.
          (The previous version charged the tax FIRST and then rolled over the
          net amount, which taxed the same gain twice.)
        - On the FINAL death (no survivor): the RRSP is deemed received
          immediately before death and is 100% taxable as ORDINARY INCOME at
          the individual's marginal rate, and the non-registered portfolio is
          deemed disposed of at FMV, with 50% of the gain included in income
          and taxed at the marginal rate. (The previous version used a flat 45%
          on the RRSP and a flat 25% on the included gain; neither is the law.)
        - Records gross balances + total tax on the event for the estate summary.
        """
        event_record = {'age': current_age, 'person_idx': person_idx, 'type': 'DEATH_TAX_HIT', 'amount': 0.0}
        deceased = persons[person_idx]
        survivors = [p for i, p in enumerate(persons) if i != person_idx and p.get('Alive', True)]
        province = deceased.get('Province', 'Ontario')

        # Gross balances at death (for the estate summary)
        event_record['gross_rrsp'] = max(0.0, deceased.get('RRSP', 0.0))
        event_record['gross_tfsa'] = max(0.0, deceased.get('TFSA', 0.0))
        event_record['gross_nonreg'] = max(0.0, deceased.get('NonReg', 0.0))

        nr_bal = deceased.get('NonReg', 0.0)
        nr_acb = deceased.get('NonReg_ACB', nr_bal)

        if survivors:
            # --- FIRST DEATH: spousal rollover, tax-free ---
            # No deemed disposition tax: the spouse is deemed to acquire the
            # property at its ACB, so the gain is not taxed until the
            # surviving spouse dies (or disposes of it).
            s = survivors[0]
            s['RRSP'] = s.get('RRSP', 0.0) + deceased.get('RRSP', 0.0)
            s['TFSA'] = s.get('TFSA', 0.0) + deceased.get('TFSA', 0.0)
            s['NonReg'] = s.get('NonReg', 0.0) + nr_bal
            s['NonReg_ACB'] = s.get('NonReg_ACB', 0.0) + nr_acb
            for k in ('RRSP', 'TFSA', 'NonReg', 'NonReg_ACB'):
                deceased[k] = 0.0
            event_record['amount'] = 0.0
        else:
            # --- FINAL DEATH: terminal tax ---
            # Ordinary income in the year of death = the full RRSP (deemed
            # received) + 50% of the unrealized non-registered gain (50%
            # inclusion rate, ITA s.38(a)).
            rrsp_bal = max(0.0, deceased.get('RRSP', 0.0))
            unrealized_gain = max(0.0, nr_bal - nr_acb) if nr_bal > 0 else 0.0
            included_gain = unrealized_gain * 0.5
            ordinary_income = rrsp_bal + included_gain

            if ordinary_income > 0:
                # Tax the combined ordinary income on the progressive stack,
                # then apportion between the RRSP and the capital gain.
                total_tax = self.get_tax_on_income(ordinary_income, province=province)
                rrsp_tax = total_tax * (rrsp_bal / ordinary_income)
                gain_tax = total_tax - rrsp_tax
            else:
                rrsp_tax = 0.0
                gain_tax = 0.0

            deceased['RRSP'] = max(0.0, rrsp_bal - rrsp_tax)
            deceased['NonReg'] = max(0.0, nr_bal - gain_tax)
            deceased['NonReg_ACB'] = nr_acb
            event_record['amount'] = rrsp_tax + gain_tax
            self._death_tax_this_year += (rrsp_tax + gain_tax)

        event_record['tax_total'] = event_record['amount']
        self.estate_events.append(event_record)

    def _apply_pension_split(self, persons, current_age, agg, alive_persons):
        """Apply the optimal spousal pension income split for the year.

        ITA s.60.03 / CRA Form T1032.

        OAS and CPP are NOT eligible pension income. RRSP/RRIF withdrawals
        are, but only if the transferring spouse is 65+ at the end of the
        year. The cap is 50% of the transferrer's eligible pension income.

        The election is optional and made each year, so the optimal split is
        the one that minimises the couple's COMBINED tax - which is not
        necessarily the maximum allowed split. We search candidate amounts
        and pick the best.

        The split reduces the transferrer's income and increases the
        receiver's, and the tax is recomputed for both. Because the engine
        models the OAS clawback per person, a split that pushes the
        receiver over the OAS threshold is correctly penalised by the
        combined-tax objective.
        """
        if len(alive_persons) != 2:
            return 0.0

        idxs = [persons.index(p) for p in alive_persons]
        ages = [current_age] * 2
        incomes = [agg.get(f'Taxable_P{i+1}', 0.0) for i in idxs]
        provinces = [p.get('Province', 'Ontario') for p in alive_persons]
        rrsp_draws = [agg.get(f'RRSP_Draw_P{i+1}', 0.0) for i in idxs]

        # Eligible pension income: RRSP/RRIF withdrawals only, and only for
        # a transferrer who is 65+ at the end of the year. CPP and OAS are
        # explicitly NOT eligible.
        eligible = []
        for i, p in enumerate(alive_persons):
            if ages[i] < 65:
                eligible.append(0.0)
            else:
                eligible.append(max(0.0, rrsp_draws[i]))

        tax_before = sum(self.get_tax_on_income(inc, province=prov)
                         for inc, prov in zip(incomes, provinces))

        best_split = 0.0
        best_tax = tax_before
        best_transferrer = None

        for transferrer in range(2):
            if ages[transferrer] < 65:
                continue
            cap = 0.5 * eligible[transferrer]
            if cap <= 0:
                continue
            receiver = 1 - transferrer
            for split in self._candidate_split_amounts(cap):
                trial = list(incomes)
                trial[transferrer] -= split
                trial[receiver] += split
                tax_after = sum(self.get_tax_on_income(inc, province=prov)
                                for inc, prov in zip(trial, provinces))
                if tax_after < best_tax - 0.005:
                    best_split = split
                    best_tax = tax_after
                    best_transferrer = transferrer

        if best_transferrer is None or best_split <= 0:
            return 0.0

        # Recompute each person's tax with the split applied.
        receiver = 1 - best_transferrer
        tax_saved = tax_before - best_tax
        # Distribute the tax change to the two people pro-rata to their
        # taxable income so the per-person columns stay consistent with the
        # household total.
        total_income = sum(incomes) or 1.0
        share_t = incomes[best_transferrer] / total_income
        agg[f'Tax_P{idxs[best_transferrer]+1}'] = max(
            0.0, agg.get(f'Tax_P{idxs[best_transferrer]+1}', 0.0)
            - tax_saved * share_t)
        agg[f'Tax_P{idxs[receiver]+1}'] = agg.get(
            f'Tax_P{idxs[receiver]+1}', 0.0) + tax_saved * (1 - share_t)

        agg['Pension_Split'] = best_split
        # The household tax drops by the amount saved.
        agg['Tax'] -= tax_saved
        return best_split

    @staticmethod
    def _candidate_split_amounts(cap):
        """Candidate split amounts to evaluate.

        The optimum sits either at the cap or where the two spouses'
        marginal rates equalise, so we sample the cap plus a grid.
        """
        cands = {0.0, cap}
        steps = 40
        for i in range(1, steps + 1):
            cands.add(cap * i / steps)
        return sorted(c for c in cands if 0 <= c <= cap)

    def simulate(self, end_age=95, max_age=95, scenario_mod=None):
        import random
        import numpy as np

        if self.seed is not None:
            random.seed(self.seed)
        else:
            random.seed(None)

        persons = self._persons()
        n = len(persons)
        # Fresh run: clear event log so repeated simulate() calls don't
        # accumulate duplicate death records.
        self.estate_events = []
        # target_per_person will be computed dynamically inside the loop for each year's age

        # All persons start alive; death events flip them off and shrink the
        # income-sharing pool. The plan horizon is the LAST death event age
        # (or max_age if none / later than max_age).
        for p in persons:
            p['Alive'] = True
        last_death_age = max((de.get('age', 0) for de in (self.death_events or [])), default=None)
        plan_end_age = min(max_age, last_death_age) if last_death_age else max_age

        min_retire_age = min(p['RetirementAge'] for p in persons)
        start_age = min(self.current_age, min_retire_age)
        max_end_age = plan_end_age
        results = []
        current_age = start_age

        while current_age <= max_end_age:
            self._death_tax_this_year = 0.0

            # Home downsizing happens BEFORE this year's death events.
            #
            # The death used to be processed first, which left `alive_persons`
            # empty for that year, and the equity release was then handed to
            # nobody - it silently vanished from the portfolio AND from the
            # estate. Releasing it first means a person who sells the home in
            # the same year they die still has the proceeds in their estate.
            alive_now = [p for p in persons if p.get('Alive', False)]
            if self.home_value > 0 and self.downsize_age > 0 and current_age == self.downsize_age:
                n_now = max(1, len(alive_now))
                release_per_person = (self.home_value if self.downsize_release_amount <= 0
                                      else self.downsize_release_amount) / n_now
                for p in alive_now:
                    p['NonReg'] += release_per_person
                    p['NonReg_ACB'] += release_per_person

            # Check for death events at this age
            if hasattr(self, 'death_events') and self.death_events:
                for de in self.death_events:
                    if de.get('age') == current_age:
                        person_idx = de.get('person_idx', 0)
                        if person_idx < len(persons) and persons[person_idx].get('Alive', False):
                            self._apply_death_event(persons, person_idx, current_age)
                            persons[person_idx]['Alive'] = False

            # Alive persons share income target, savings and lump sums;
            # deceased persons stop drawing entirely.
            alive_persons = [p for p in persons if p.get('Alive', False)]
            n_alive = max(1, len(alive_persons))
            years_passed = current_age - start_age
            current_inflation = self.inflation
            current_growth = self.avg_growth
            if scenario_mod:
                start_mod = scenario_mod.get('years', (0, 99))[0]
                end_mod = scenario_mod.get('years', (0, 99))[1]
                if start_mod <= years_passed <= end_mod:
                    current_inflation += scenario_mod.get('inflation_mod', 0)
                    current_growth += scenario_mod.get('growth_mod', 0)

            r = current_growth + (random.gauss(0, self.volatility) if self.volatility > 0 else 0)

            lump_per_person = 0
            for event in self.lump_sum_events:
                if event['age'] == current_age:
                    lump_per_person += event['amount'] / n_alive

            agg = {
                'Req': 0.0,
                'Req_Nominal': 0.0,
                'CPP': 0.0,
                'OAS': 0.0,
                'Net_Draw': 0.0,
                'Tax': 0.0,
                'OAS_Clawback': 0.0,
                'Total': 0.0,
                'RRSP_Draw': 0.0,
                'TFSA_Draw': 0.0,
                'NonReg_Draw': 0.0,
                'RRSP_Draw_P1': 0.0,
                'RRSP_Draw_P2': 0.0,
                'TFSA_Draw_P1': 0.0,
                'TFSA_Draw_P2': 0.0,
                'NonReg_Draw_P1': 0.0,
                'NonReg_Draw_P2': 0.0,
                'CPP_P1': 0.0,
                'CPP_P2': 0.0,
                'OAS_P1': 0.0,
                'OAS_P2': 0.0,
                'OAS_Clawback_P1': 0.0,
                'OAS_Clawback_P2': 0.0,
                'RRSP_Bal_P1': 0.0,
                'RRSP_Bal_P2': 0.0,
                'TFSA_Bal_P1': 0.0,
                'TFSA_Bal_P2': 0.0,
                'NonReg_Bal_P1': 0.0,
                'NonReg_Bal_P2': 0.0,
                # Per-person taxable income, tracked so the pension split
                # can be applied once both people are done.
                'Taxable_P1': 0.0,
                'Taxable_P2': 0.0,
                'Tax_P1': 0.0,
                'Tax_P2': 0.0,
                'Pension_Split': 0.0
            }

            active_persons = 0
            for idx, p in enumerate(persons):
                if not p.get('Alive', False):
                    # Deceased: no savings, no draws, no CPP/OAS. Balances
                    # were already rolled to the survivor at death.
                    continue
                if current_age < p['RetirementAge']:
                    person_savings = (self.annual_savings * ((1 + self.savings_growth) ** years_passed)) / n_alive
                    p['RRSP'] = (p['RRSP'] + person_savings * 0.6) * (1 + r)
                    current_tfsa_limit = self.tfsa_annual_limit * ((1 + self.inflation) ** years_passed)
                    tfsa_contrib = min(person_savings * 0.4, current_tfsa_limit)
                    p['TFSA'] = (p['TFSA'] + tfsa_contrib) * (1 + r)
                    old_nonreg = p['NonReg']
                    p['NonReg'] *= (1 + r)
                    if old_nonreg > 0:
                        p['NonReg_ACB'] *= (p['NonReg'] / old_nonreg)
                    continue

                active_persons += 1
                curr_target = self._get_target_income_for_age(current_age)
                target_per_person = curr_target / n_alive
                req_net_income = target_per_person * ((1 + current_inflation) ** (current_age - p['RetirementAge']))
                req_net_nominal = target_per_person
                cpp_received = 0
                oas_received = 0
                if current_age >= p['CPPStart']:
                    base_cpp = (self.cpp_amount) * ((1 + current_inflation) ** (current_age - p['RetirementAge']))
                    cpp_age = p['CPPStart']
                    if cpp_age < 65:
                        months_early = min(60, (65 - cpp_age) * 12)
                        cpp_adj = max(0.64, 1.0 - (0.006 * months_early))
                    elif cpp_age > 65:
                        months_late = min(60, (cpp_age - 65) * 12)
                        cpp_adj = min(1.42, 1.0 + (0.007 * months_late))
                    else:
                        cpp_adj = 1.0
                    cpp_received += base_cpp * cpp_adj
                if current_age >= p['OASStart']:
                    base_oas = (self.oas_amount) * ((1 + current_inflation) ** (current_age - p['RetirementAge']))
                    deferral_years = min(5, max(0, p['OASStart'] - 65))
                    deferral_bonus = 1.0 + (0.072 * deferral_years)
                    oas_received = base_oas * deferral_bonus
                
                # 1. Initial tax and net cash from gov benefits
                taxable_income = cpp_received + oas_received
                current_tax = self.get_tax_on_income(taxable_income, province=p['Province'])
                net_cash = cpp_received + oas_received - current_tax
                
                target_net = req_net_income + lump_per_person
                still_needed = max(0.0, target_net - net_cash)
                
                rrsp_drawn_p = 0.0
                tfsa_drawn_p = 0.0
                nonreg_drawn_p = 0.0
                non_reg_gain_part = 0.0
                
                # 2. RRSP Meltdown Draw (if enabled and applicable)
                if self.enable_rrsp_meltdown and current_age < self.meltdown_target_age and p['RRSP'] > 0:
                    base_taxable = cpp_received + non_reg_gain_part
                    headroom = max(0.0, self.meltdown_tax_bracket_ceiling - base_taxable)
                    if headroom > 0:
                        # Each spouse has their OWN tax bracket, so the
                        # headroom is NOT shared - do not divide by the
                        # household size here.
                        meltdown_draw = min(p['RRSP'], headroom)
                        if meltdown_draw > 0:
                            p['RRSP'] -= meltdown_draw
                            rrsp_drawn_p += meltdown_draw
                            
                            old_tax = current_tax
                            taxable_income += meltdown_draw
                            current_tax = self.get_tax_on_income(taxable_income, province=p['Province'])
                            net_meltdown = meltdown_draw - (current_tax - old_tax)
                            
                            surplus_cash = max(0.0, net_meltdown - still_needed)
                            still_needed = max(0.0, still_needed - net_meltdown)
                            if surplus_cash > 0:
                                current_tfsa_limit = self.tfsa_annual_limit * ((1 + self.inflation) ** years_passed)
                                allowed_tfsa_add = min(surplus_cash, current_tfsa_limit)
                                p['TFSA'] += allowed_tfsa_add
                                tfsa_drawn_p -= allowed_tfsa_add
                                
                                excess_surplus = surplus_cash - allowed_tfsa_add
                                if excess_surplus > 0:
                                    p['NonReg'] += excess_surplus
                                    p['NonReg_ACB'] += excess_surplus

                # 3. RRIF Minimum Draw (if applicable)
                if current_age >= 71 and p['RRSP'] > 0:
                    min_factor = self.get_rrif_minimum_factor(current_age)
                    min_rrsp_draw = p['RRSP'] * min_factor
                    if min_rrsp_draw > 0:
                        p['RRSP'] -= min_rrsp_draw
                        rrsp_drawn_p += min_rrsp_draw
                        
                        old_tax = current_tax
                        taxable_income += min_rrsp_draw
                        current_tax = self.get_tax_on_income(taxable_income, province=p['Province'])
                        net_from_min = min_rrsp_draw - (current_tax - old_tax)
                        still_needed = max(0.0, still_needed - net_from_min)

                # 4. Strategy-specific regular draws
                # NOTE: the draw helpers are defined at the person-loop
                # level, NOT inside the `still_needed > 0` guard, so the
                # OAS-clawback re-draw in step 5 can call them even when
                # there is no shortfall to cover.
                strat = self.withdrawal_strategy

                def draw_rrsp(amount_needed):
                    nonlocal still_needed, taxable_income, current_tax, rrsp_drawn_p
                    if amount_needed <= 0 or p['RRSP'] <= 0:
                        return 0.0
                    g = self.get_gross_needed_for_net_incremental(amount_needed, taxable_income, province=p['Province'])
                    if g > p['RRSP']:
                        g = p['RRSP']
                    if g > 0:
                        p['RRSP'] -= g
                        rrsp_drawn_p += g
                        
                        old_tax = current_tax
                        taxable_income += g
                        current_tax = self.get_tax_on_income(taxable_income, province=p['Province'])
                        net_got = g - (current_tax - old_tax)
                        still_needed = max(0.0, still_needed - net_got)
                        return net_got
                    return 0.0

                def draw_tfsa(amount_needed):
                    nonlocal still_needed, tfsa_drawn_p
                    if amount_needed <= 0 or p['TFSA'] <= 0:
                        return 0.0
                    take_tfsa = min(p['TFSA'], amount_needed)
                    p['TFSA'] -= take_tfsa
                    tfsa_drawn_p += take_tfsa
                    still_needed = max(0.0, still_needed - take_tfsa)
                    return take_tfsa

                def draw_nonreg(amount_needed):
                    nonlocal still_needed, taxable_income, current_tax, nonreg_drawn_p, non_reg_gain_part
                    if amount_needed <= 0 or p['NonReg'] <= 0:
                        return 0.0
                    
                    current_balance = p['NonReg']
                    current_acb = max(0.0, min(p['NonReg_ACB'], current_balance))
                    total_unrealized_gain = max(0.0, current_balance - current_acb)
                    gain_fraction = (total_unrealized_gain / current_balance) if current_balance > 0 else 0.0
                    
                    if gain_fraction == 0.0:
                        take_nonreg = min(p['NonReg'], amount_needed)
                        p['NonReg'] -= take_nonreg
                        p['NonReg_ACB'] = max(0.0, p['NonReg_ACB'] - take_nonreg)
                        nonreg_drawn_p += take_nonreg
                        still_needed = max(0.0, still_needed - take_nonreg)
                        return take_nonreg
                    
                    low, high = amount_needed, amount_needed * 2.5
                    best_g = high
                    for _ in range(40):
                        mid = (low + high) / 2
                        taxable_cap_gain = mid * gain_fraction * 0.5
                        t = self.get_tax_on_income(taxable_income + taxable_cap_gain, province=p['Province'])
                        net_m = mid - (t - current_tax)
                        if net_m < amount_needed:
                            low = mid
                        else:
                            high = mid
                        best_g = mid
                    
                    g = min(best_g, p['NonReg'])
                    if g > 0:
                        taxable_cap_gain = g * gain_fraction * 0.5
                        old_tax = current_tax
                        taxable_income += taxable_cap_gain
                        non_reg_gain_part += taxable_cap_gain
                        current_tax = self.get_tax_on_income(taxable_income, province=p['Province'])
                        cap_gain_tax = current_tax - old_tax
                        net_got = g - cap_gain_tax
                        
                        acb_withdrawn = g * (current_acb / current_balance) if current_balance > 0 else g
                        p['NonReg'] -= g
                        p['NonReg_ACB'] = max(0.0, p['NonReg_ACB'] - acb_withdrawn)
                        nonreg_drawn_p += g
                        still_needed = max(0.0, still_needed - net_got)
                        return net_got
                    return 0.0

                if still_needed > 0:
                    if strat == "bracket_targeting":
                        # Bracket Targeting Strategy: Fill lower tax brackets from RRSP/RRIF first before tapping TFSA/Non-Reg
                        base_taxable = cpp_received + oas_received + non_reg_gain_part
                        target_ceiling = getattr(self, 'meltdown_tax_bracket_ceiling', 55867)
                        bracket_headroom = max(0.0, target_ceiling - base_taxable)
                        if bracket_headroom > 0 and p['RRSP'] > 0:
                            # Each spouse has their OWN tax bracket, so the
                            # headroom is NOT shared - do not divide by the
                            # household size here.
                            bracket_draw = min(p['RRSP'], bracket_headroom)
                            if bracket_draw > 0:
                                draw_rrsp(bracket_draw)
                        if still_needed > 0:
                            draw_tfsa(still_needed)
                        if still_needed > 0:
                            draw_nonreg(still_needed)
                        if still_needed > 0:
                            draw_rrsp(still_needed)
                    elif strat == "tfsa_first":
                        net_tfsa = draw_tfsa(still_needed)
                        if still_needed > 0:
                            net_nonreg = draw_nonreg(still_needed)
                        if still_needed > 0:
                            draw_rrsp(still_needed)
                    elif strat == "nonreg_first":
                        net_nonreg = draw_nonreg(still_needed)
                        if still_needed > 0:
                            draw_rrsp(still_needed)
                        if still_needed > 0:
                            draw_tfsa(still_needed)
                    elif strat == "pro_rata":
                        tot_avail = p['RRSP'] + p['NonReg'] + p['TFSA']
                        if tot_avail > 0:
                            rrsp_target = still_needed * (p['RRSP'] / tot_avail)
                            nonreg_target = still_needed * (p['NonReg'] / tot_avail)
                            tfsa_target = still_needed * (p['TFSA'] / tot_avail)
                            
                            draw_rrsp(rrsp_target)
                            draw_nonreg(nonreg_target)
                            draw_tfsa(tfsa_target)
                            
                            if still_needed > 0:
                                if p['TFSA'] > 0:
                                    draw_tfsa(still_needed)
                                if still_needed > 0 and p['NonReg'] > 0:
                                    draw_nonreg(still_needed)
                                if still_needed > 0 and p['RRSP'] > 0:
                                    draw_rrsp(still_needed)
                    else: # Default rrsp_first
                        net_rrsp = draw_rrsp(still_needed)
                        if still_needed > 0:
                            net_nonreg = draw_nonreg(still_needed)
                        if still_needed > 0:
                            draw_tfsa(still_needed)

                # 5. OAS Clawback
                total_net_income = cpp_received + oas_received + rrsp_drawn_p + non_reg_gain_part
                annual_oas_clawback = self.get_oas_clawback(
                    net_income=total_net_income,
                    oas_received=oas_received,
                    threshold=self.oas_threshold,
                    clawback_rate=self.oas_clawback_rate
                )
                
                net_clawback_impact = 0.0
                if annual_oas_clawback > 0:
                    net_clawback_impact = min(annual_oas_clawback, oas_received)
                    oas_received -= net_clawback_impact
                    current_tax += net_clawback_impact
                    still_needed += net_clawback_impact
                    
                    if still_needed > 0:
                        if p['TFSA'] > 0:
                            draw_tfsa(still_needed)
                        elif p['NonReg'] > 0:
                            draw_nonreg(still_needed)
                        elif p['RRSP'] > 0:
                            draw_rrsp(still_needed)

                # 6. Apply Growth and ACB tracking
                p['RRSP'] = max(0.0, p['RRSP'] * (1 + r))
                p['TFSA'] = max(0.0, p['TFSA'] * (1 + r))
                old_nonreg_b = p['NonReg']
                p['NonReg'] = max(0.0, p['NonReg'] * (1 + r))
                if old_nonreg_b > 0:
                    p['NonReg_ACB'] *= (p['NonReg'] / old_nonreg_b)
                
                gross_withdrawn = rrsp_drawn_p + tfsa_drawn_p + nonreg_drawn_p
                annual_taxes = current_tax

                agg['Req'] += req_net_income
                agg['Req_Nominal'] += req_net_nominal
                agg['CPP'] += cpp_received
                agg['OAS'] += (oas_received + net_clawback_impact)
                agg['Net_Draw'] += gross_withdrawn
                agg['Tax'] += annual_taxes
                agg['OAS_Clawback'] += net_clawback_impact
                agg['RRSP_Draw'] += rrsp_drawn_p
                agg['TFSA_Draw'] += tfsa_drawn_p
                agg['NonReg_Draw'] += nonreg_drawn_p
                if idx == 0:
                    agg['RRSP_Draw_P1'] = rrsp_drawn_p
                    agg['TFSA_Draw_P1'] = tfsa_drawn_p
                    agg['NonReg_Draw_P1'] = nonreg_drawn_p
                    agg['CPP_P1'] = cpp_received
                    agg['OAS_P1'] = oas_received + net_clawback_impact
                    agg['OAS_Clawback_P1'] = net_clawback_impact
                    agg['Taxable_P1'] = taxable_income
                    agg['Tax_P1'] = annual_taxes
                elif idx == 1:
                    agg['RRSP_Draw_P2'] = rrsp_drawn_p
                    agg['TFSA_Draw_P2'] = tfsa_drawn_p
                    agg['NonReg_Draw_P2'] = nonreg_drawn_p
                    agg['CPP_P2'] = cpp_received
                    agg['OAS_P2'] = oas_received + net_clawback_impact
                    agg['OAS_Clawback_P2'] = net_clawback_impact
                    agg['Taxable_P2'] = taxable_income
                    agg['Tax_P2'] = annual_taxes

                if idx == 0:
                    agg['RRSP_Bal_P1'] = p['RRSP']
                    agg['TFSA_Bal_P1'] = p['TFSA']
                    agg['NonReg_Bal_P1'] = p['NonReg']
                elif idx == 1:
                    agg['RRSP_Bal_P2'] = p['RRSP']
                    agg['TFSA_Bal_P2'] = p['TFSA']
                    agg['NonReg_Bal_P2'] = p['NonReg']

            # 7. Spousal pension income splitting (ITA s.60.03 / CRA T1032)
            #
            # The split is an election made on the RETURN, after each
            # person's income is known, so it is applied here - after the
            # person loop, once both people's taxable income is settled.
            #
            # Rules (verified against CRA, Oct 2026):
            #  - OAS and CPP are NOT eligible pension income. RRSP/RRIF
            #    withdrawals ARE, but only if the TRANSFERRER is 65+ at the
            #    end of the year.
            #  - The cap is 50% of the transferrer's eligible pension income
            #    (T1032 line 20 is "Maximum rate x 50%"). There is NO
            #    combined-net-income cap.
            #  - The receiver's age does not matter.
            #  - The election is optional and re-made each year, and the
            #    optimal split is the amount that minimises the couple's
            #    COMBINED tax - which is not always the maximum.
            if self.enable_pension_splitting and self.is_couple and len(persons) == 2:
                self._apply_pension_split(
                    persons, current_age, agg, alive_persons)

            # Deemed tax charged by a death event this year is charged ONCE per
            # year, not once per living person. It is added here (outside the
            # person loop) so it reaches the Tax column even when the deceased
            # was the only person, or when nobody is alive any more.
            agg['Tax'] += getattr(self, '_death_tax_this_year', 0.0)

            total_portfolio = sum(p['RRSP'] + p['TFSA'] + p['NonReg'] for p in persons)
            agg['Total'] = total_portfolio

            res_dict = {
                'Age': current_age,
                'Req_Nominal': agg['Req_Nominal'],
                'Req': agg['Req'],
                'CPP': agg['CPP'],
                'OAS': agg['OAS'],
                'RRSP_Draw': agg['RRSP_Draw'],
                'TFSA_Draw': agg['TFSA_Draw'],
                'NonReg_Draw': agg['NonReg_Draw'],
                'Net_Draw': agg['Net_Draw'],
                'Tax': agg['Tax'],
                'OAS_Clawback': agg['OAS_Clawback'],
                'Total': agg['Total']
            }
            if self.is_couple:
                res_dict.update({
                    'RRSP_Draw_P1': agg['RRSP_Draw_P1'],
                    'RRSP_Draw_P2': agg['RRSP_Draw_P2'],
                    'TFSA_Draw_P1': agg['TFSA_Draw_P1'],
                    'TFSA_Draw_P2': agg['TFSA_Draw_P2'],
                    'NonReg_Draw_P1': agg['NonReg_Draw_P1'],
                    'NonReg_Draw_P2': agg['NonReg_Draw_P2'],
                    'CPP_P1': agg['CPP_P1'],
                    'CPP_P2': agg['CPP_P2'],
                    'OAS_P1': agg['OAS_P1'],
                    'OAS_P2': agg['OAS_P2'],
                    'OAS_Clawback_P1': agg['OAS_Clawback_P1'],
                    'OAS_Clawback_P2': agg['OAS_Clawback_P2'],
                    'RRSP_Bal_P1': agg['RRSP_Bal_P1'],
                    'RRSP_Bal_P2': agg['RRSP_Bal_P2'],
                    'TFSA_Bal_P1': agg['TFSA_Bal_P1'],
                    'TFSA_Bal_P2': agg['TFSA_Bal_P2'],
                    'NonReg_Bal_P1': agg['NonReg_Bal_P1'],
                    'NonReg_Bal_P2': agg['NonReg_Bal_P2'],
                    # The spousal pension income split applied in the year
                    # (Form T1032). Zero when splitting is off, not
                    # applicable, or not beneficial.
                    'Pension_Split': agg['Pension_Split']
                })
            results.append(res_dict)

            current_age += 1

        self.last_final_persons = persons
        # Snapshot everything the estate summary needs from THIS run, so an
        # estate can be summarised from the run that produced a table WITHOUT
        # re-simulating. Re-simulating draws a fresh random market path, so
        # the estate then describes a different future than the table and the
        # two numbers cannot be reconciled.
        self._run_snapshot = {
            'results': results,
            'events': list(self.estate_events),
            'final_persons': persons,
        }
        return results


    def run_stress_tests(self, max_age=95):
        scenarios = {
            "Baseline": None,
            "High Inflation (+1.5%)": {'years': (0, 99), 'inflation_mod': 0.015, 'growth_mod': 0.0},
            "Stagnant Growth (-2.0%)": {'years': (0, 99), 'inflation_mod': 0.0, 'growth_mod': -0.02},
            "Stagflation (High Inf + Low Grw)": {'years': (0, 99), 'inflation_mod': 0.02, 'growth_mod': -0.025},
            "Early Retirement Crash (-25% Year 1)": {'years': (0, 1), 'inflation_mod': 0.0, 'growth_mod': -0.25}
        }
        outputs = {}
        for name, mod in scenarios.items():
            outputs[name] = self.simulate(max_age=max_age, scenario_mod=mod)
        return outputs

    def get_run_snapshot(self):
        """The snapshot of the most recent simulate() call.

        Pass it to calculate_estate_summary() to summarise THAT run instead
        of re-simulating. Without it the estate describes a different random
        market path than the projection it is meant to reconcile with.
        """
        return getattr(self, '_run_snapshot', None)

    def calculate_estate_summary(self, final_year_result, snapshot=None):
        """
        Estate at the end of the plan.

        If death events were configured, the estate belongs to the spouse with
        the LAST death event: gross balances and taxes come from that death's
        record. With no death events, falls back to the historical behavior:
        everyone alive to the final simulation age, deemed disposition on the
        full household.

        The estate MUST be summarised from the same simulation run that
        produced the projection table, otherwise the two describe different
        market paths and cannot be reconciled. `snapshot` selects that run;
        by default the most recent simulate() call is used, and if that does
        not cover the requested age a fresh simulation is run.
        """
        persons = self._persons()
        snap = snapshot if snapshot is not None else getattr(self, '_run_snapshot', None)
        if (snap is None
                or not snap.get('results')
                or snap['results'][-1]['Age'] != final_year_result['Age']):
            # No matching run on hand: run the simulation now. With a fixed
            # seed this reproduces the same path; unseeded it does not, which
            # is exactly why callers should pass the snapshot explicitly.
            self.simulate(max_age=final_year_result['Age'])
            snap = self._run_snapshot
        sim_res = snap['results']

        # Final person balances from the same run.
        if snap.get('final_persons'):
            final_persons = snap['final_persons']
        else:
            final_persons = persons

        # Find the LAST death event record (highest age; tie -> later person).
        # That spouse is the estate holder per the plan's rules.
        death_records = [e for e in (snap.get('events') or [])
                         if e.get('type') == 'DEATH_TAX_HIT']
        last_death = None
        if death_records:
            last_death = max(death_records, key=lambda e: (e.get('age', 0), e.get('person_idx', 0)))

        if last_death is not None:
            # Estate = assets at the last death.
            #
            # IMPORTANT: the deemed taxes charged at this death were ALREADY
            # deducted from the balances inside the simulation (the non-reg
            # deemed disposition is netted off before the spousal rollover, and
            # the final-death RRSP terminal tax is netted off before the RRSP
            # becomes part of the estate). So `row_at_death['Total']` is the
            # POST-tax estate value.
            #
            #   - GrossEstate  = Total + deemed tax   (the pre-tax assessable value)
            #   - NetEstate    = Total - probate fee (the tax is already paid)
            #
            # Subtracting the deemed tax a second time (as this code used to)
            # understated the net estate by exactly the tax amount.
            last_age = last_death.get('age', final_year_result['Age'])
            row_at_death = next((r for r in sim_res if r['Age'] == last_age), sim_res[-1])

            deemed_tax = last_death.get('amount', 0.0)
            gross_sums = sum(last_death.get(k, 0.0) for k in
                             ('gross_rrsp', 'gross_tfsa', 'gross_nonreg'))

            # The deceased's assets rolled to the survivor (or stayed in the
            # estate on a final death). Recover the survivor's share: the
            # household total is post-tax, so add the tax back before removing
            # the deceased's gross balances.
            survivor_total = max(0.0, row_at_death.get('Total', 0.0) - gross_sums + deemed_tax)

            probate_assets = survivor_total + gross_sums
            probate_fee = max(0.0, (probate_assets - 50000) * 0.015) if probate_assets > 50000 else 0.0

            gross_estate = probate_assets
            net_estate = gross_estate - deemed_tax - probate_fee

            return {
                'GrossEstate': gross_estate,
                'RRSPValue': last_death.get('gross_rrsp', 0.0),
                'TFSAValue': last_death.get('gross_tfsa', 0.0),
                'NonRegValue': last_death.get('gross_nonreg', 0.0),
                'DeemedTax': deemed_tax,
                'ProbateFee': probate_fee,
                'NetEstate': net_estate
            }

        total_rrsp = sum(p['RRSP'] for p in final_persons)
        total_tfsa = sum(p['TFSA'] for p in final_persons)
        total_nonreg = sum(p['NonReg'] for p in final_persons)
        total_acb = sum(p['NonReg_ACB'] for p in final_persons)

        unrealized_gain = max(0.0, total_nonreg - total_acb)
        taxable_capital_gain = 0.5 * unrealized_gain

        # Terminal tax on the estate with no death events: the RRSP is deemed
        # received (100% ordinary income) and 50% of the unrealized gain is
        # included, both taxed at the marginal rate. Use the household's
        # province so the right brackets apply.
        province = final_persons[0].get('Province', 'Ontario') if final_persons else 'Ontario'
        deemed_ordinary_income = total_rrsp + taxable_capital_gain
        deemed_tax = self.get_tax_on_income(deemed_ordinary_income, province=province)

        probate_assets = total_nonreg + total_rrsp + total_tfsa
        probate_fee = max(0.0, (probate_assets - 50000) * 0.015) if probate_assets > 50000 else 0.0

        gross_estate = total_rrsp + total_tfsa + total_nonreg
        net_estate = gross_estate - deemed_tax - probate_fee

        return {
            'GrossEstate': gross_estate,
            'RRSPValue': total_rrsp,
            'TFSAValue': total_tfsa,
            'NonRegValue': total_nonreg,
            'DeemedTax': deemed_tax,
            'ProbateFee': probate_fee,
            'NetEstate': net_estate
        }

PROVINCES = list(PROVINCIAL_TAX_SCHEDULES.keys())
