class RuleError(Exception):  # "this is not allowed"
    pass

def clean(allergen):  # "Tree nuts" -> "tree_nut"
    return allergen.strip().lower().replace(" ", "_").rstrip("s")

def problem(user, dish, extra_allergens=()):
    """Returns why this dish is unsafe, or None if it is safe."""
    blocked = {clean(a) for a in [*user.allergens, *extra_allergens]}
    found = blocked & {clean(a) for a in dish.allergens}  # & = items in both sets
    if found:
        return f"{dish.name} contains {', '.join(found)}"
    if user.diet == "veg" and dish.veg_type != "veg":
        return f"{dish.name} is not vegetarian"
    if user.diet == "jain" and not (dish.jain_friendly and dish.veg_type == "veg"):
        return f"{dish.name} is not Jain-friendly"
    if user.diet == "eggetarian" and dish.veg_type == "nonveg":
        return f"{dish.name} is non-veg"
    return None