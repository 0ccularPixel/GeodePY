NATIVE_SERVERS_CPP = r"""
#include <Geode/modify/CCHttpClient.hpp>
#include <Geode/modify/GManager.hpp>
#include <Geode/modify/MusicDownloadManager.hpp>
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
    int id = store->getIntegerForKey("geodepy-next-server-id", 0);
    while (find(id)) ++id;
    if (saveDir.empty()) saveDir = std::to_string(id);
    if (!validSaveDir(saveDir)) return -1;
    if (std::any_of(records.begin(), records.end(), [&](Record const& r) { return r.saveDir == saveDir; })) return -1;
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
    if (saveDir.empty()) saveDir = it->saveDir;
    if (!validSaveDir(saveDir)) return false;
    if (std::any_of(records.begin(), records.end(), [&](Record const& r) { return r.id != id && r.saveDir == saveDir; })) return false;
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
        if (!gpy_servers::sessionMatches()) {
            GManager::setup();
            return;
        }
        auto saveDir = gpy_servers::currentSaveDir();
        if (!saveDir.empty()) {
            auto root = geode::dirs::getSaveDir() / "gdpses" / saveDir;
            std::error_code ec;
            std::filesystem::create_directories(root, ec);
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
    void save() {
        if (gpy_servers::sessionMatches()) GManager::save();
    }
};

class $modify(GeodePyServerMusicDownloadManager, MusicDownloadManager) {
    std::string pathForSFXFolder(int id) {
        auto saveDir = gpy_servers::currentSaveDir();
        if (saveDir.empty()) return MusicDownloadManager::pathForSFXFolder(id);
        return geode::utils::string::pathToString(geode::dirs::getSaveDir() / "gdpses" / saveDir / "");
    }
    std::string pathForSongFolder(int id) {
        auto saveDir = gpy_servers::currentSaveDir();
        if (saveDir.empty()) return MusicDownloadManager::pathForSongFolder(id);
        return geode::utils::string::pathToString(geode::dirs::getSaveDir() / "gdpses" / saveDir / "");
    }
};
"""