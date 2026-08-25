def get_context(context):
    """Keep the public landing page independent from Desk session state."""
    context.no_cache = 1
    return context
