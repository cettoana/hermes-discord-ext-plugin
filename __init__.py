try:
    from . import schemas, tools  # pyright: ignore[reportAttributeAccessIssue]
except ImportError:
    import schemas  # type: ignore[no-redef]
    import tools  # type: ignore[no-redef]


def register(ctx):
    ctx.register_tool(
        name="create_forum_post",
        toolset="discord",
        schema=schemas.CREATE_FORUM_POST,
        handler=tools.create_forum_post,
    )
    ctx.register_tool(
        name="send_embed_message",
        toolset="discord",
        schema=schemas.SEND_EMBED_MESSAGE,
        handler=tools.send_embed_message,
    )
