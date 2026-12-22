#pragma once
#include <cmath>
#include <iomanip>
#include <map>
#include <regex>
#include <sstream>
#include <string>

namespace TaskVariant {
using Real = long double;
using std::string;
struct Input {
    std::map<string, Real> values;
    string error;
};
struct Output {
    long long capital;
    Real operating, financial;
};

// A flat JSON object with literal keys and numeric values.
inline Input parse(const string& body) {
    Input in;
    if (body.size() > 2048) return {{}, "Body too long"};
    static const std::regex item(
        R"rx("([a-z_]+)"[ \r\n\t]*:[ \r\n\t]*)rx"
        R"rx((-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?)rx"
        R"rx((?:[eE][+-]?[0-9]+)?))rx");
    size_t pos = 0;
    auto take = [&](char ch) {
        pos = body.find_first_not_of(" \t\r\n", pos);
        if (pos == string::npos || body[pos] != ch) return false;
        ++pos;
        return true;
    };
    if (!take('{')) return {{}, "Expected object"};
    do {
        pos = body.find_first_not_of(" \t\r\n", pos);
        std::smatch m;
        if (pos == string::npos || !std::regex_search(
                body.cbegin()+pos, body.cend(), m, item,
                std::regex_constants::match_continuous))
            return {{}, "Expected numeric field"};
        try {
            if (!in.values.emplace(m[1].str(), std::stold(m[2])).second)
                return {{}, "Duplicate key"};
        } catch (const std::exception&) {
            return {{}, "Number out of range"};
        }
        pos += m.length();
    } while (take(','));
    if (!take('}') || body.find_first_not_of(" \t\r\n",pos)!=string::npos)
        return {{}, "Invalid JSON"};
    return in;
}

inline string validate(const Input& in) {
    if (!in.error.empty()) return in.error;
    for (string k : {"revenue","stock","wip","goods","payable"}) {
        auto it = in.values.find(k);
        if (it == in.values.end()) return "Missing: " + k;
        Real n = it->second;
        bool sales = k == "revenue";
        if (!std::isfinite(n) || n < (sales ? 0 : 1)
            || n > (sales ? 1e12L : 365))
            return "Out of range: " + k;
    }
    return in.values.size() == 5 ? "" : "Unexpected field";
}

inline Output calculate(const Input& in) {
    const auto& v = in.values;
    Real days = v.at("stock") + v.at("wip") + v.at("goods");
    return {std::llround(v.at("revenue") * days / 365),
            days, days - v.at("payable")};
}

// Required reduction to make the financial cycle nonpositive.
inline Real reduction(const Output& o) {
    if (o.financial <= 0) return 0;
    if (o.operating - o.financial < 3) return -1;
    return o.financial;
}

inline string to_json(const Output& o) {
    std::ostringstream s;
    s << std::setprecision(15)
      << "{\"capital\":\"Потребность в ОК: " << o.capital
      << "\",\"operating\":\"Операционный цикл: " << o.operating
      << " дней\",\"financial\":\"Финансовый цикл: "
      << o.financial << " дней\"}";
    return s.str();
}
}
