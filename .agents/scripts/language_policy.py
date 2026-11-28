"""Language guidance for coordinator and worker messages."""

CHAT_LANGUAGES = ('auto', 'en', 'ru', 'zh-CN')
COORDINATOR_REPLY = {
    'auto': 'Follow the language of the user’s request.',
    'en': 'Use English by default.',
    'ru': 'Use Russian by default.',
    'zh-CN': 'Use Simplified Chinese by default.',
}

WORKER_INSTRUCTIONS = (
    'Working language: English for task and tool text, agent/coordinator messages, '
    'analysis summaries, reports, handoffs, queue comments and commits. '
    'You are an internal worker. '
    'Preserve verbatim evidence, identifiers, paths, localized product strings and quotations.'
)


def primary_instructions(language='auto'):
    """Generate the coordinator policy for the selected direct-chat language."""
    if language not in CHAT_LANGUAGES:
        raise ValueError('Unsupported chat language: ' + str(language))
    return (
        'Working language: English for task and tool text, agent messages, analysis summaries, '
        'reports, handoffs, project documentation and commits. '
        'Direct replies to the user: ' + COORDINATOR_REPLY[language] +
        ' Follow any explicit language request for a reply or deliverable. '
        'An agent/coordinator recipient is internal even when its message is visible in the UI. '
        'Delegate concise English task packets. Preserve verbatim evidence, identifiers, paths, '
        'localized product strings and quotations.'
    )


PRIMARY_INSTRUCTIONS = primary_instructions()
