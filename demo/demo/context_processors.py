from ithibati import conf


def demo(request):
    return {"addressed": conf.identifier() == "email"}
