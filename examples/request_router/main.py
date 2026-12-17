import geodepy

geodepy.name = "Request Router"
geodepy.id = "example.request-router"
geodepy.desc = "Demonstrates generic request interception and persistent settings."
geodepy.version = "1.0.0"
geodepy.developer = "OccularPixel"
geodepy.geode = "6.1.0"

@geodepy.on_load
def on_load():
    geodepy.set_saved("api-source", geodepy.get_saved("api-source", "official"))

@geodepy.on_web_request
def route_api_requests(url: str) -> str:
    source = geodepy.get_saved("api-source", "official")
    if source == "community":
        return url.replace("https://api.geode-sdk.org", "https://open-geode.ir")
    return url

@geodepy.on_menu
def menu():
    geodepy.button("Use Official API", on_click=use_official)
    geodepy.button("Use Community API", on_click=use_community)

@geodepy.on_click
def use_official():
    geodepy.set_saved("api-source", "official")

@geodepy.on_click
def use_community():
    geodepy.set_saved("api-source", "community")
