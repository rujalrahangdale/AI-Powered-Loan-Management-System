def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> float:
    """
    Calculate Equated Monthly Installment (EMI).

    Formula: EMI = P × r × (1+r)^n / ((1+r)^n - 1)
    Where:
        P = principal
        r = monthly interest rate (annual_rate / 12 / 100)
        n = tenure_months
    """
    if annual_rate == 0:
        return principal / tenure_months

    r = annual_rate / 12 / 100
    n = tenure_months
    emi = principal * r * (1 + r) ** n / ((1 + r) ** n - 1)
    return round(emi, 2)
