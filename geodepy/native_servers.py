NATIVE_SERVERS_CPP = r"""
#include <Geode/modify/CCHttpClient.hpp>
#include <Geode/modify/GManager.hpp>
#include <Geode/modify/MusicDownloadManager.hpp>
#include <Geode/modify/MenuLayer.hpp>
#include <Geode/ui/Popup.hpp>
#include <Geode/ui/TextInput.hpp>
#include <Geode/ui/ScrollLayer.hpp>
#include <Geode/cocos/support/user_default/CCUserDefault.h>
#include <filesystem>
#include <vector>
#include <string>
#include <algorithm>
#include <cctype>

namespace gpy_servers {
struct Record { int id; std::string name; std::string url; std::string saveDir; };
static std::vector<Record> records;
static cocos2d::CCUserDefault* prefs() { return cocos2d::CCUserDefault::sharedUserDefault(); }

static bool validURL(std::string const& value) {
    auto scheme = value.find("://");
    if (scheme == std::string::npos) return false;
    auto protocol = value.substr(0, scheme);
    if (protocol != "http" && protocol != "https") return false;
    auto hostStart = scheme + 3;
    auto hostEnd = value.find('/', hostStart);
    auto host = value.substr(hostStart, hostEnd == std::string::npos ? std::string::npos : hostEnd - hostStart);
    if (host.empty() || host.find('@') != std::string::npos || host.find_first_of(" \\t\\r\\n?#") != std::string::npos) return false;
    if (value.find_first_of("?#") != std::string::npos) return false;
    return true;
}
static bool validSaveDir(std::string const& value) {
    if (value.empty() || value == "." || value == "..") return false;
    return std::all_of(value.begin(), value.end(), [](unsigned char c) {
        return std::isalnum(c) || c == '_' || c == '-';
    });
}
static bool sameSaveDir(std::string const& a, std::string const& b) {
    if (a.size() != b.size()) return false;
    for (std::size_t i = 0; i < a.size(); ++i) {
        if (std::tolower(static_cast<unsigned char>(a[i])) != std::tolower(static_cast<unsigned char>(b[i]))) return false;
    }
    return true;
}
static void load() {
    records.clear();
    auto store = prefs();
    int count = std::clamp(store->getIntegerForKey("geodepy-servers-count", 0), 0, 512);
    for (int i = 0; i < count; ++i) {
        auto key = std::to_string(i);
        Record r;
        r.id = store->getIntegerForKey(("geodepy-server-" + key + "-id").c_str(), -1);
        r.name = store->getStringForKey(("geodepy-server-" + key + "-name").c_str(), "");
        r.url = store->getStringForKey(("geodepy-server-" + key + "-url").c_str(), "");
        r.saveDir = store->getStringForKey(("geodepy-server-" + key + "-save").c_str(), "");
        if (r.id >= 0 && validURL(r.url) && validSaveDir(r.saveDir)) records.push_back(std::move(r));
    }
}
static void persist() {
    auto store = prefs();
    store->setIntegerForKey("geodepy-servers-count", static_cast<int>(records.size()));
    for (std::size_t i = 0; i < records.size(); ++i) {
        auto key = std::to_string(i);
        store->setIntegerForKey(("geodepy-server-" + key + "-id").c_str(), records[i].id);
        store->setStringForKey(("geodepy-server-" + key + "-name").c_str(), records[i].name);
        store->setStringForKey(("geodepy-server-" + key + "-url").c_str(), records[i].url);
        store->setStringForKey(("geodepy-server-" + key + "-save").c_str(), records[i].saveDir);
    }
    store->flush();
}
static Record const* find(int id) {
    load();
    auto it = std::find_if(records.begin(), records.end(), [id](Record const& r) { return r.id == id; });
    return it == records.end() ? nullptr : &*it;
}
static int registerServer(std::string name, std::string url, std::string saveDir) {
    load();
    if (name.find_first_not_of(" \\t\\r\\n") == std::string::npos || !validURL(url)) return -1;
    auto store = prefs();
    int id = std::max(0, store->getIntegerForKey("geodepy-next-server-id", 0));
    while (find(id)) ++id;
    if (saveDir.empty()) saveDir = std::to_string(id);
    if (!validSaveDir(saveDir)) return -1;
    if (std::any_of(records.begin(), records.end(), [&](Record const& r) { return sameSaveDir(r.saveDir, saveDir); })) return -1;
    std::error_code pathError;
    auto savePath = geode::dirs::getSaveDir() / "gdpses" / saveDir;
    if (std::filesystem::exists(std::filesystem::path(savePath.string()), pathError) || pathError) return -1;
    if (url.back() != '/') url += '/';
    store->setIntegerForKey("geodepy-next-server-id", id + 1);
    records.push_back({id, std::move(name), std::move(url), std::move(saveDir)});
    persist();
    return id;
}
static bool updateServer(int id, std::string name, std::string url, std::string saveDir) {
    load();
    auto it = std::find_if(records.begin(), records.end(), [id](Record const& r) { return r.id == id; });
    if (it == records.end() || name.find_first_not_of(" \\t\\r\\n") == std::string::npos || !validURL(url)) return false;
    if (saveDir.empty() || sameSaveDir(saveDir, it->saveDir)) saveDir = it->saveDir;
    if (!validSaveDir(saveDir)) return false;
    if (std::any_of(records.begin(), records.end(), [&](Record const& r) { return r.id != id && sameSaveDir(r.saveDir, saveDir); })) return false;
    if (saveDir != it->saveDir) {
        auto oldPath = geode::dirs::getSaveDir() / "gdpses" / it->saveDir;
        auto newPath = geode::dirs::getSaveDir() / "gdpses" / saveDir;
        std::error_code pathError;
        if (std::filesystem::exists(std::filesystem::path(newPath.string()), pathError) || pathError) return false;
        pathError.clear();
        if (std::filesystem::exists(std::filesystem::path(oldPath.string()), pathError)) {
            if (pathError) return false;
            std::filesystem::rename(std::filesystem::path(oldPath.string()), std::filesystem::path(newPath.string()), pathError);
            if (pathError) return false;
        } else if (pathError) {
            return false;
        }
    }
    if (url.back() != '/') url += '/';
    it->name = std::move(name); it->url = std::move(url); it->saveDir = std::move(saveDir);
    persist(); return true;
}
static bool removeServer(int id) {
    load();
    if (id == prefs()->getIntegerForKey("geodepy-current-server", -1)) return false;
    auto old = records.size();
    records.erase(std::remove_if(records.begin(), records.end(), [id](Record const& r) { return r.id == id; }), records.end());
    if (records.size() == old) return false;
    persist(); return true;
}
static long long count() { load(); return static_cast<long long>(records.size()); }
static int idAt(long long index) { load(); return index >= 0 && static_cast<std::size_t>(index) < records.size() ? records[static_cast<std::size_t>(index)].id : -1; }
static int currentID() { return prefs()->getIntegerForKey("geodepy-current-server", -1); }
static bool switchTo(int id) {
    if (id != -1 && !find(id)) return false;
    prefs()->setIntegerForKey("geodepy-current-server", id);
    prefs()->flush();
    return true;
}
static std::string field(int id, int which) {
    auto r = find(id); if (!r) return {};
    if (which == 0) return r->name;
    if (which == 1) return r->url;
    return r->saveDir;
}
static std::string currentURL() {
    auto r = find(currentID()); return r ? r->url : std::string();
}
static std::string currentSaveDir() {
    auto r = find(currentID()); return r ? r->saveDir : std::string();
}
static bool audioFix() { return prefs()->getBoolForKey("geodepy-servers-audio-fix", false); }
static void setAudioFix(bool value) {
    prefs()->setBoolForKey("geodepy-servers-audio-fix", value);
    prefs()->flush();
}
static int sessionID() {
    static int id = currentID();
    return id;
}
static std::string const& sessionSaveDir() {
    static std::string dir = currentSaveDir();
    return dir;
}
static bool sessionMatches() { return currentID() == sessionID() && currentSaveDir() == sessionSaveDir(); }
static bool startsWith(std::string const& value, std::string const& prefix) {
    return value.size() >= prefix.size() && value.compare(0, prefix.size(), prefix) == 0;
}
}

class $modify(GeodePyServerHttpClient, CCHttpClient) {
    void send(CCHttpRequest* request) {
        auto target = gpy_servers::currentURL();
        if (!target.empty() && request) {
            auto original = std::string(request->getUrl());
            static std::string const musicPrefix = "https://www.newgrounds.com/audio/download/";
            if (gpy_servers::startsWith(original, musicPrefix) && !gpy_servers::audioFix()) {
                auto rewritten = target;
                if (rewritten.back() != '/') rewritten += '/';
                rewritten += "music/";
                rewritten += original.substr(musicPrefix.size());
                request->setUrl(rewritten.c_str());
                CCHttpClient::send(request);
                return;
            }
            static std::vector<std::string> const roots = {
                "http://www.boomlings.com/database/",
                "https://www.boomlings.com/database/",
                "http://www.boomlings.com/",
                "https://www.boomlings.com/"
            };
            for (auto const& root : roots) {
                if (gpy_servers::startsWith(original, root)) {
                    auto rewritten = target;
                    if (rewritten.back() != '/') rewritten += '/';
                    rewritten += original.substr(root.size());
                    request->setUrl(rewritten.c_str());
                    break;
                }
            }
        }
        CCHttpClient::send(request);
    }
};

class $modify(GeodePyServerGManager, GManager) {
    void setup() {
        if (getUserObject("DONT_CHANGE_DIR"_spr)) {
            GManager::setup();
            return;
        }
        if (!gpy_servers::sessionMatches()) {
            GManager::setup();
            return;
        }
        auto saveDir = gpy_servers::currentSaveDir();
        if (!saveDir.empty()) {
            auto root = geode::dirs::getSaveDir() / "gdpses" / saveDir;
            std::error_code ec;
            std::filesystem::create_directories(std::filesystem::path(root.string()), ec);
            if (ec) {
                log::error("GeodePy server save directory could not be created: {}", ec.message());
                return;
            }
#ifdef GEODE_IS_IOS
            auto prefix = fmt::format("save/gdpses/{}/", saveDir);
            if (!gpy_servers::startsWith(m_fileName, prefix)) m_fileName = prefix + m_fileName;
#else
            auto prefix = fmt::format("gdpses/{}/", saveDir);
            if (!gpy_servers::startsWith(m_fileName, prefix)) m_fileName = prefix + m_fileName;
#endif
        }
        GManager::setup();
    }
    bool save(bool async) {
        if (gpy_servers::sessionMatches()) return GManager::save(async);
        return false;
    }
};

class $modify(GeodePyServerMusicDownloadManager, MusicDownloadManager) {
    std::string pathForSFXFolder(int id) {
        auto saveDir = gpy_servers::currentSaveDir();
        if (saveDir.empty()) return MusicDownloadManager::pathForSFXFolder(id);
        return (geode::dirs::getSaveDir() / "gdpses" / saveDir / "").string();
    }
    std::string pathForSongFolder(int id) {
        auto saveDir = gpy_servers::currentSaveDir();
        if (saveDir.empty()) return MusicDownloadManager::pathForSongFolder(id);
        return geode::utils::string::pathToString(geode::dirs::getSaveDir() / "gdpses" / saveDir / "");
    }
};

class GPYServerEditorPopup;
class GPYServerListPopup : public Popup {
protected:
    bool init();
public:
    static GPYServerListPopup* create();
    void onAdd(CCObject* sender);
    void onUse(CCObject* sender);
    void onEdit(CCObject* sender);
    void onDelete(CCObject* sender);
    void onToggleAudioFix(CCObject* sender);
};

class GPYServerEditorPopup : public Popup {
protected:
    int m_serverID = -1;
    TextInput* m_nameInput = nullptr;
    TextInput* m_urlInput = nullptr;
    TextInput* m_saveInput = nullptr;
    bool init(int serverID);
public:
    static GPYServerEditorPopup* create(int serverID = -1);
    void onSave(CCObject* sender);
};

GPYServerListPopup* GPYServerListPopup::create() {
    auto ret = new GPYServerListPopup();
    if (ret && ret->init()) { ret->autorelease(); return ret; }
    CC_SAFE_DELETE(ret);
    return nullptr;
}

bool GPYServerListPopup::init() {
    if (!Popup::init(340.f, 285.f, "geode.loader/GE_square03.png")) return false;
    this->setTitle("GDPS Switcher");
    auto scroll = ScrollLayer::create({300.f, 175.f});
    if (!scroll) return false;
    scroll->setPosition({20.f, 55.f});
    m_mainLayer->addChild(scroll);
    auto content = scroll->m_contentLayer;
    int rows = static_cast<int>(gpy_servers::count()) + 1;
    float contentHeight = std::max(175.f, static_cast<float>(rows) * 48.f);
    content->setContentSize({300.f, contentHeight});
    for (int index = 0; index < rows; ++index) {
        int serverID = index == 0 ? -1 : gpy_servers::idAt(index - 1);
        std::string serverName = serverID == -1 ? "RobTop (Official)" : gpy_servers::field(serverID, 0);
        std::string serverURL = serverID == -1 ? "www.boomlings.com" : gpy_servers::field(serverID, 1);
        float y = contentHeight - 24.f - static_cast<float>(index) * 48.f;
        auto label = CCLabelBMFont::create(serverName.c_str(), "bigFont.fnt");
        label->setScale(.42f);
        label->setAnchorPoint({0.f, .5f});
        label->setPosition({8.f, y + 9.f});
        label->limitLabelWidth(130.f, .42f, 0.f);
        content->addChild(label);
        auto urlLabel = CCLabelBMFont::create(serverURL.c_str(), "chatFont.fnt");
        urlLabel->setScale(.38f);
        urlLabel->setAnchorPoint({0.f, .5f});
        urlLabel->setPosition({8.f, y - 9.f});
        urlLabel->limitLabelWidth(130.f, .38f, 0.f);
        content->addChild(urlLabel);
        auto menu = CCMenu::create();
        menu->setPosition({230.f, y});
        content->addChild(menu);
        auto useLabel = CCLabelBMFont::create(serverID == gpy_servers::currentID() ? "In Use" : "Use", "bigFont.fnt");
        useLabel->setScale(.42f);
        auto useButton = CCMenuItemSpriteExtra::create(useLabel, this, menu_selector(GPYServerListPopup::onUse));
        useButton->setTag(serverID);
        useButton->setEnabled(serverID != gpy_servers::currentID());
        menu->addChild(useButton);
        useButton->setPosition({-62.f, 0.f});
        if (serverID >= 0) {
            auto editLabel = CCLabelBMFont::create("Edit", "bigFont.fnt");
            editLabel->setScale(.42f);
            auto editButton = CCMenuItemSpriteExtra::create(editLabel, this, menu_selector(GPYServerListPopup::onEdit));
            editButton->setTag(serverID);
            menu->addChild(editButton);
            editButton->setPosition({0.f, 0.f});
            auto deleteLabel = CCLabelBMFont::create("Delete", "bigFont.fnt");
            deleteLabel->setScale(.42f);
            auto deleteButton = CCMenuItemSpriteExtra::create(deleteLabel, this, menu_selector(GPYServerListPopup::onDelete));
            deleteButton->setTag(serverID);
            deleteButton->setEnabled(serverID != gpy_servers::currentID());
            menu->addChild(deleteButton);
            deleteButton->setPosition({62.f, 0.f});
        }
    }
    auto addLabel = CCLabelBMFont::create("Add Server", "bigFont.fnt");
    addLabel->setScale(.55f);
    auto addButton = CCMenuItemSpriteExtra::create(addLabel, this, menu_selector(GPYServerListPopup::onAdd));
    m_buttonMenu->addChildAtPosition(addButton, Anchor::Bottom, {0.f, 8.f});
    auto audioLabel = CCLabelBMFont::create(
        gpy_servers::audioFix() ? "Newgrounds Audio: Direct" : "Newgrounds Audio: GDPS Mirror",
        "bigFont.fnt"
    );
    audioLabel->setScale(.42f);
    auto audioButton = CCMenuItemSpriteExtra::create(audioLabel, this, menu_selector(GPYServerListPopup::onToggleAudioFix));
    m_buttonMenu->addChildAtPosition(audioButton, Anchor::Bottom, {0.f, 34.f});
    scroll->scrollToTop();
    return true;
}

void GPYServerListPopup::onAdd(CCObject*) {
    this->onClose(nullptr);
    GPYServerEditorPopup::create()->show();
}
void GPYServerListPopup::onUse(CCObject* sender) {
    int id = sender->getTag();
    if (!gpy_servers::switchTo(id)) return;
    geode::createQuickPopup("Restart required",
        "The server selection has been saved. Restart Geometry Dash to apply the new save directory safely.",
        "Later", "Restart", [](FLAlertLayer*, bool restart) {
            if (restart) geode::utils::game::restart(true);
        });
}
void GPYServerListPopup::onEdit(CCObject* sender) {
    int id = sender->getTag();
    this->onClose(nullptr);
    GPYServerEditorPopup::create(id)->show();
}
void GPYServerListPopup::onDelete(CCObject* sender) {
    int id = sender->getTag();
    geode::createQuickPopup("Remove server?",
        "This removes the server entry only. Its save files are kept.",
        "Cancel", "Remove", [this, id](FLAlertLayer*, bool remove) {
            if (remove) {
                gpy_servers::removeServer(id);
                this->onClose(nullptr);
                GPYServerListPopup::create()->show();
            }
        });
}
void GPYServerListPopup::onToggleAudioFix(CCObject*) {
    gpy_servers::setAudioFix(!gpy_servers::audioFix());
    this->onClose(nullptr);
    GPYServerListPopup::create()->show();
}

GPYServerEditorPopup* GPYServerEditorPopup::create(int serverID) {
    auto ret = new GPYServerEditorPopup();
    if (ret && ret->init(serverID)) { ret->autorelease(); return ret; }
    CC_SAFE_DELETE(ret);
    return nullptr;
}
bool GPYServerEditorPopup::init(int serverID) {
    if (!Popup::init(320.f, 230.f, "geode.loader/GE_square03.png")) return false;
    m_serverID = serverID;
    this->setTitle(serverID < 0 ? "Add Server" : "Edit Server");
    std::string name = serverID < 0 ? "" : gpy_servers::field(serverID, 0);
    std::string url = serverID < 0 ? "" : gpy_servers::field(serverID, 1);
    std::string saveDir = serverID < 0 ? "" : gpy_servers::field(serverID, 2);
    m_nameInput = TextInput::create(270.f, "Server Name");
    m_urlInput = TextInput::create(270.f, "https://server.example/database/");
    m_saveInput = TextInput::create(270.f, "Save directory (optional)");
    if (!m_nameInput || !m_urlInput || !m_saveInput) return false;
    m_nameInput->setString(name);
    m_nameInput->setCommonFilter(CommonFilter::Text);
    m_nameInput->setPosition({160.f, 160.f});
    m_mainLayer->addChild(m_nameInput);
    m_urlInput->setString(url);
    m_urlInput->setFilter("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~:/?#[]@!    m_nameInput = TextInput::create(270.f, "Server Name");
    m_nameInput->setString(name);
    m_nameInput->setCommonFilter(CommonFilter::Text);
    m_nameInput->setPosition({160.f, 160.f});
    m_mainLayer->addChild(m_nameInput);
    m_urlInput = TextInput::create(270.f, "https://server.example/database/");
    m_urlInput->setString(url);
    m_urlInput->setFilter("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~:/?#[]@!$&'()*+,;=%");
    m_urlInput->setPosition({160.f, 112.f});
    m_mainLayer->addChild(m_urlInput);
    m_saveInput = TextInput::create(270.f, "Save directory (optional)");
    if (!m_nameInput || !m_urlInput || !m_saveInput) return false;
    m_saveInput->setString(saveDir);'()*+,;=%");
    m_urlInput->setPosition({160.f, 112.f});
    m_mainLayer->addChild(m_urlInput);
    m_saveInput->setString(saveDir);
    m_saveInput->setFilter("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_");
    m_saveInput->setPosition({160.f, 64.f});
    m_mainLayer->addChild(m_saveInput);
    auto saveLabel = CCLabelBMFont::create("Save", "bigFont.fnt");
    saveLabel->setScale(.6f);
    auto saveButton = CCMenuItemSpriteExtra::create(saveLabel, this, menu_selector(GPYServerEditorPopup::onSave));
    m_buttonMenu->addChildAtPosition(saveButton, Anchor::Bottom, {0.f, 8.f});
    return true;
}
void GPYServerEditorPopup::onSave(CCObject*) {
    auto name = m_nameInput->getString();
    auto url = m_urlInput->getString();
    auto saveDir = m_saveInput->getString();
    bool success = m_serverID < 0
        ? gpy_servers::registerServer(name, url, saveDir) >= 0
        : gpy_servers::updateServer(m_serverID, name, url, saveDir);
    if (!success) {
        geode::createQuickPopup("Invalid server",
            "Check that the name and HTTP(S) database URL are valid and that the save directory is unique.",
            "OK", nullptr);
        return;
    }
    bool changedActiveServer = m_serverID >= 0 && m_serverID == gpy_servers::currentID();
    this->onClose(nullptr);
    GPYServerListPopup::create()->show();
    if (changedActiveServer) {
        geode::createQuickPopup("Restart required",
            "The active server settings changed. Restart Geometry Dash before saving again.",
            "Later", "Restart", [](FLAlertLayer*, bool restart) {
                if (restart) geode::utils::game::restart(true);
            });
    }
}

class $modify(GeodePyServerMenuLayer, MenuLayer) {
    bool init() {
        if (!MenuLayer::init()) return false;
        if (auto menu = this->getChildByID("bottom-menu")) {
            if (!menu->getChildByID("geodepy-server-switcher")) {
                auto sprite = CircleButtonSprite::createWithSpriteFrameName(
                    "GJ_optionsBtn_001.png", 1.f, CircleBaseColor::Green, CircleBaseSize::MediumAlt
                );
                if (!sprite) return true;
                auto button = CCMenuItemSpriteExtra::create(
                    sprite, this, menu_selector(GeodePyServerMenuLayer::openServerList)
                );
                if (!button) return true;
                button->setID("geodepy-server-switcher");
                menu->addChild(button);
                menu->updateLayout();
            }
        }
        return true;
    }
    void openServerList(CCObject*) {
        GPYServerListPopup::create()->show();
    }
};

"""