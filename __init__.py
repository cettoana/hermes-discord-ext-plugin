try:
    from . import schemas, tools  # pyright: ignore[reportAttributeAccessIssue]
except ImportError:
    import schemas  # type: ignore[no-redef]
    import tools  # type: ignore[no-redef]


_TOOLS = [
    ("create_forum_post", "CREATE_FORUM_POST", "create_forum_post"),
    ("send_embed_message", "SEND_EMBED_MESSAGE", "send_embed_message"),
    ("edit_message", "EDIT_MESSAGE", "edit_message"),
    ("delete_message", "DELETE_MESSAGE", "delete_message"),
    ("add_reaction", "ADD_REACTION", "add_reaction"),
    ("remove_reaction", "REMOVE_REACTION", "remove_reaction"),
]


def register(ctx):
    for tool_name, schema_name, handler_name in _TOOLS:
        ctx.register_tool(
            name=tool_name,
            toolset="discord",
            schema=getattr(schemas, schema_name),
            handler=getattr(tools, handler_name),
        )
