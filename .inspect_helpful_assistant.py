import ast, json, pathlib
p = pathlib.Path('agent_starter_pack/agents/helpful_assistant/app/agent.py')
src = p.read_text()
mod = ast.parse(src)
result = {'root_agent': {'defined': False}, 'app': {'defined': False}}
for node in mod.body:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name):
                name = target.id
                if name == 'root_agent':
                    result['root_agent']['defined'] = True
                    val = node.value
                    if isinstance(val, ast.Call):
                        result['root_agent']['call'] = True
                        # find keywords
                        tools_kw = None
                        for kw in val.keywords:
                            if kw.arg == 'tools':
                                tools_kw = kw.value
                        if tools_kw and isinstance(tools_kw, ast.List):
                            result['root_agent']['tools_count'] = len(tools_kw.elts)
                if name == 'app':
                    result['app']['defined'] = True
                    val = node.value
                    if isinstance(val, ast.Call):
                        # look for name arg in keywords or first positional
                        app_name = None
                        for kw in val.keywords:
                            if kw.arg == 'name' and isinstance(kw.value, ast.Constant):
                                app_name = kw.value.value
                        result['app']['name'] = app_name
# also search for top-level function defs
funcs = [n.name for n in mod.body if isinstance(n, ast.FunctionDef)]
result['functions'] = funcs
print(json.dumps(result, indent=2))
