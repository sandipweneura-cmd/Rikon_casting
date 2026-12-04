/** @odoo-module **/

import { NavBar } from "@web/webclient/navbar/navbar";
import { patch } from "@web/core/utils/patch";
import { useState, useExternalListener } from "@odoo/owl";

patch(NavBar.prototype, {
    setup() {
        super.setup();
        this.searchState = useState({
            query: "",
            results: [],
            selectedIndex: -1,
        });

        // Close search results dropdown when clicking outside
        useExternalListener(document, "click", (ev) => {
            const container = this.root.el && this.root.el.querySelector(".o_navbar_search_container");
            if (container && !container.contains(ev.target)) {
                this.searchState.results = [];
                this.searchState.selectedIndex = -1;
            }
        });
    },

    get isMCastApp() {
        return this.currentApp && this.currentApp.xmlid === "casting_management.menu_mcast_root";
    },

    onSearchInput(ev) {
        const query = ev.target.value;
        this.searchState.query = query;
        this.searchState.selectedIndex = -1; // Reset keyboard selection on input change

        if (!query.trim()) {
            this.searchState.results = [];
            return;
        }

        // Fetch all menus in the system
        const allMenus = this.menuService.getAll();
        const mCastRootId = this.currentApp.id;

        // Filter menus:
        // 1. Must belong to the mCast app (appID === mCastRootId)
        // 2. Must have an actionID (leaf nodes that actually route somewhere)
        // 3. Name must match query
        const matches = allMenus.filter(menu => {
            if (!menu.actionID || !menu.name || menu.appID !== mCastRootId) {
                return false;
            }
            return menu.name.toLowerCase().includes(query.toLowerCase());
        });

        // Build the menu path (e.g. "Reports > Stores > Wip Report") and return result items
        this.searchState.results = matches.map(menu => {
            return {
                id: menu.id,
                name: menu.name,
                path: this.getMenuPath(menu),
                menu: menu,
            };
        }).slice(0, 10); // limit to 10 results
    },

    onKeyDown(ev) {
        const results = this.searchState.results;
        if (!results.length) {
            return;
        }

        if (ev.key === "ArrowDown") {
            ev.preventDefault();
            this.searchState.selectedIndex = (this.searchState.selectedIndex + 1) % results.length;
        } else if (ev.key === "ArrowUp") {
            ev.preventDefault();
            this.searchState.selectedIndex = (this.searchState.selectedIndex - 1 + results.length) % results.length;
        } else if (ev.key === "Enter") {
            ev.preventDefault();
            const selectedIndex = this.searchState.selectedIndex;
            if (selectedIndex >= 0 && selectedIndex < results.length) {
                this.onSearchResultClick(results[selectedIndex].menu);
            }
        } else if (ev.key === "Escape") {
            ev.preventDefault();
            this.searchState.query = "";
            this.searchState.results = [];
            this.searchState.selectedIndex = -1;
        }
    },

    getMenuPath(menu) {
        const path = [];
        let current = menu;
        // Traverse up to find parent names until we reach the root app
        while (current && current.parentID) {
            const parent = this.menuService.getMenu(current.parentID);
            if (parent && parent.parentID && parent.id !== this.currentApp.id) {
                path.unshift(parent.name);
            }
            current = parent;
        }
        return path.join(" > ");
    },

    onSearchResultClick(menu) {
        // Clear query and results upon selection
        this.searchState.query = "";
        this.searchState.results = [];
        this.searchState.selectedIndex = -1;
        this.menuService.selectMenu(menu);
    }
});
