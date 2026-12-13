from .recall import before_turn
from .learning import Learning,FIELDS
from pathlib import Path

def register(ctx):
    from hermes_constants import get_hermes_home
    agent=Learning(Path(get_hermes_home())/'experience-recall'/'ratings.sqlite3')
    ctx.register_hook('pre_llm_call',before_turn)
    ctx.register_hook('pre_llm_call',agent.host)
    ctx.register_hook('transform_tool_result',agent.transform)
    desc='Optional evidence-based advisory rating. Use earlier experience receipt and new same-candidate request_goal_revision check_id with method. changed only when the lesson changed your decision, irrelevant for unrelated advice, missing for a needed absent lesson, no_effect otherwise. Skip unknown. Never infer approval.'
    ctx.register_tool(name='experience_evaluate',toolset='experience_recall',description=desc,handler=agent.evaluate,schema={'name':'experience_evaluate','description':desc,'parameters':{'type':'object','additionalProperties':False,'properties':FIELDS,'required':list(FIELDS)}})
