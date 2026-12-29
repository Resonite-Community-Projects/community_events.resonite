document.addEventListener('alpine:init', () => {
    Alpine.data('communityModal', () => ({
        isOpen: false,
        modalTitle: '',
        modalBodyContent: '',
        modalActionButtonText: '',
        saveCallback: () => {},
        //activeTab: 'events',
        communities: [],

        openModal(title, actionButtonText, content, saveCallback) {
            this.modalTitle = title;
            this.modalBodyContent = content;
            this.modalActionButtonText = actionButtonText;
            this.saveCallback = saveCallback || (() => {});
            this.isOpen = true;
            document.documentElement.classList.add('no-scroll');
        },

        closeModal() {
            this.isOpen = false;
            document.documentElement.classList.remove('no-scroll');
            this.modalBodyContent = '';
        },

        async reloadCommunityList() {
            const type = this.activeTab === 'events' ? 'event' : 'stream';

            try {
                const response = await fetch(`/v2/admin/communities/?type=${type}`, {
                    credentials: 'include'
                });
                if (!response.ok) {
                    throw new Error(`Failed to fetch ${type} community list data: ${response.statusText}`);
                }
                const data = await response.json();
                this.communities = data;
            } catch (error) {
                console.error(`Error reloading community list:`, error);
                createNotification('Failed to reload community list', 'is-danger');
                this.communities = [];
            }
        },

        async handleCommunityAction(action, community, communityType) {
            let toggle_enabled_action = ''
            let title = '';
            let actionButton = '';
            let content = null;
            let saveFunc = null;

            const validateRequiredFields = () => {
                let isValid = true;

                const requiredFields = ['name', 'external_id', 'platform', 'languages'];

                const platformInput = document.querySelector('select[name="platform"]');
                const platformValue = platformInput ? platformInput.value : '';

                requiredFields.forEach(fieldName => {

                    if (fieldName === 'languages' && platformValue == 'JSON_COMMUNITY_EVENT') {
                        return;
                    }

                    const input = document.querySelector(`input[name="${fieldName}"], textarea[name="${fieldName}"], select[name="${fieldName}"]`);

                    if (!input) {
                        return;
                    }

                    if (!input.value.trim()) {
                        input.required = true;
                        let errorEl = document.querySelector(`.${fieldName}-error`);
                        if (!errorEl) {
                            errorEl = document.createElement('p');
                            errorEl.className = `help ${fieldName}-error`;
                            errorEl.style.color = 'red';
                            input.parentElement.appendChild(errorEl);
                        }
                        errorEl.textContent = `Field is required`;
                        isValid = false;
                    } else {
                        const errorEl = document.querySelector(`.${fieldName}-error`);
                        if (errorEl) {
                            input.required = false;
                            errorEl.textContent = '';
                        }
                    }
                });

                return isValid;
            };

            const performBackendAction = async (method, body = null) => {
                try {
                    const response = await fetch(`/v2/admin/communities/${community.id || ''}`, {
                        method,
                        credentials: 'include',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: body ? JSON.stringify(body) : null,
                    });

                    if (!response.ok) {
                        createNotification('Community update failed', 'is-danger');
                        throw new Error(`Failed to ${action} community: ${response.statusText}`);
                    }

                    createNotification('Community update successfully', 'is-success');
                    this.reloadCommunityList();
                } catch (error) {
                    console.error(`Error during ${action} action:`, error);
                }
            };

            const serializeFormData = () => {
                const inputs = document.getElementById('modal-body').querySelectorAll('input, textarea, select');
                if (!inputs.length) {
                    console.error("No input, textarea, or select elements found in the modal body.");
                    return null;
                }
                const body = {};
                inputs.forEach(input => {
                    if (input.type === 'checkbox') {
                        if (!body[input.name]) body[input.name] = {};
                        body[input.name][input.value] = input.checked;
                    } else if (input.type === 'radio') {
                        if (input.checked) {
                            body[input.name] = input.value;
                        }
                    } else {
                        body[input.name] = input.value;
                    }
                });
                return body;
            };

            switch (action) {
                case 'add':
                    title = `Add ${communityType} community`;
                    actionButton = 'Create';
                    content = await getCommunityForm('add', null, communityType);
                    saveFunc = async () => {
                        if (!validateRequiredFields()) {
                            return;
                        }

                        const body = serializeFormData();
                        if (!body) return;
                        await performBackendAction('POST', body);
                        this.closeModal();
                    };
                    break;

                case 'auto_add_discord':
                    title = `Select a ${communityType} community to add from Discord`;
                    actionButton = 'Create';
                    content = await getListDiscordCommunities();
                    saveFunc = async () => {
                        const body = serializeFormData();
                        if (!body) return;
                        if (!body.selectedCommunityId) {
                            createNotification('Please select a community before continuing.', 'is-warning');
                            return;
                        }

                        try {
                            const response = await fetch(`/v2/admin/setup/communities/discord/import/${body.selectedCommunityId || ''}`, {
                                method: 'POST',
                                credentials: 'include',
                                headers: {
                                    'Content-Type': 'application/json',
                                },
                                body: JSON.stringify({ id: body.selectedCommunityId, visibility: body.visibility })
                            });

                            if (!response.ok) {
                                throw new Error(`Import failed: ${response.statusText}`);
                            }

                            createNotification('Community successfully added from Discord.', 'is-success');
                            this.reloadCommunityList();
                        } catch (err) {
                            console.error('Import failed', err);
                            createNotification('Failed to add community from Discord.', 'is-danger');
                        }
                        this.closeModal();
                    };
                    break;

                case 'edit':
                    title = `Edit ${communityType} Community`;
                    actionButton = 'Save';
                    content = await getCommunityForm('edit', community.id, communityType);
                    saveFunc = async () => {
                        if (!validateRequiredFields()) {
                            return;
                        }

                        const body = serializeFormData();
                        if (!body) return;
                        await performBackendAction('PATCH', body);
                        this.closeModal();
                    };
                    break;

                case 'info':
                    title = `Community ${communityType} Info`;
                    actionButton = 'Close';
                    content = await getCommunityInfo(community.id, communityType);
                    saveFunc = () => this.closeModal();
                    break;

                case 'delete':
                    title = `Delete ${communityType} community`;
                    actionButton = 'Delete';
                    content = `<p>Are you sure you want to delete this community?</p>`;
                    saveFunc = async () => {
                        await performBackendAction('DELETE');
                        this.closeModal();
                    };
                    break;

                case 'toggle_enabled':
                    toggle_enabled_action = `${community.enabled ? "Disable" : "Enable"}`
                    title = `${toggle_enabled_action} ${communityType} community`;
                    actionButton = toggle_enabled_action;
                    content = `
                    <p>Are you sure you want to ${toggle_enabled_action.toLowerCase()} this community?</p>
                    <input type="hidden" name="name" value="${community.name}">
                    <input type="hidden" name="external_id" value="${community.external_id}">
                    <input type="hidden" name="platform" value="${community.platform}">
                    <input type="hidden" name="languages" value="${community.languages}">
                    <input type="hidden" name="enabled" value="${!community.enabled}">
                    <input type="hidden" name="tags" value="${community.tags}">
                    `;
                    saveFunc = async () => {
                        if (!validateRequiredFields()) {
                            return;
                        }

                        const body = serializeFormData();
                        if (!body) return;
                        await performBackendAction('PATCH', body);
                        this.closeModal();
                    };
                    break;

                default:
                    console.error('Unknown action:', action);
                    return;
            }
            this.openModal(title, actionButton, content, saveFunc);
        }
    }));
});

async function getListDiscordCommunities() {
    let communitiesList = {};
    try {
        const response = await fetch(`/v2/admin/setup/communities/discord/`, {
            credentials: 'include'
        });
        if (!response.ok) {
            throw new Error(`Failed to fetch Discord community list: ${response.statusText}`);
        }
        communities = await response.json();
    } catch (error) {
        console.error("Error fetching Discord community list:", error);
        return [];
    }

    const formHTML = `
        <form id="discord-community-form" x-data="{ selected: null, visibility: 'PRIVATE' }">

            <div class="field mb-4">
                <label class="label">Visibility</label>
                <div class="buttons has-addons">
                    <label class="button" :class="{ 'is-primary': visibility === 'PUBLIC' }">
                        <input type="radio" name="visibility" value="PUBLIC" class="is-hidden" x-model="visibility">
                        PUBLIC
                    </label>
                    <label class="button" :class="{ 'is-primary': visibility === 'PRIVATE' }">
                        <input type="radio" name="visibility" value="PRIVATE" class="is-hidden" x-model="visibility">
                        PRIVATE
                    </label>
                </div>
            </div>


            <div class="">
                ${communities.map(c => {

                    let updateAtText = '--';
                    let updateAtBgColor = '#EDE9FE';
                    let updateAtFgColor = '#5B21B6';


                    if (c.updated_at) {
                        updateAtDate = new Date(c.updated_at);
                        updateAtText = updateAtDate.toISOString().split('T')[0];

                        const nowDate = new Date();
                        const diffDays = (nowDate - updateAtDate) / (1000 * 60 * 60 * 24);

                        if (diffDays < 7) {
                            updateAtBgColor = '#DCFCE7';
                            updateAtFgColor = '#166534';
                        } else if (diffDays < 15) {
                            updateAtBgColor = '#FEF3C7';
                            updateAtFgColor = '#62400E';
                        } else {
                            updateAtBgColor = '#FEE2E2';
                            updateAtFgColor = '#991B1B';
                        }
                    }

                    return `
                    <label class="box cursor-pointer" style="display: block">
                        <div class="columns is-vcentered">
                            <div class="column py-0 is-1">
                                <input type="radio" name="selectedCommunityId" value="${c.id}" class="mr-2" x-model="selected">
                            </div>
                            <div class="column py-0">
                                <div class="columns m-0">
                                    <div class="column py-0 is-one-third is-align-content-center">
                                        <img class="" src="${c.logo}" alt="Community logo">
                                    </div>
                                    <div class="column">
                                        <div class="columns m-0 is-flex-direction-column is-justify-content-space-between" style="height: 100%;">
                                            <strong>${c.name}</strong><br>
                                            <span class="has-text-grey">${c.default_description || 'No description available'}</span><br>
                                            <small><strong>ID:</strong> ${c.external_id}</small>
                                            <div>
                                                <span class="tag" style="background-color: #DBEAFE; color: #1E3A8A;">First seen: ${c.created_at ? c.created_at.split('T')[0] : '--'}</span><span class="tag" style="background-color: ${updateAtBgColor}; color: ${updateAtFgColor}">Last seen: ${updateAtText}</span>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </label>
                    `;
                }).join('')}
            </div>
        </form>
    `;
    return formHTML;
}

async function getCommunityForm(action, communityId = null, communityType = null) {
    let communityData = {};

    if (action == 'edit') {
        if (!communityId) {
            return "Error: can't load form. No community id."
        }

        try {
            const response = await fetch(`/v2/admin/communities/${communityId}`, {
                credentials: 'include'
            });
            if (!response.ok) {
                throw new Error(`Failed to fetch community data: ${response.statusText}`);
            }
            communityData = await response.json();
        } catch (error) {
            console.error("Error fetching community data:", error);
            return "Error: can't load form. Failed to fetch community data."
        }

        if (!communityData) {
            return "Error: can't load form. No community data."
        }
    }

    let communityRemoteListings = ''

    const nameValue = communityData.name || '';
    const platformIdValue = communityData.external_id || '';
    const platformValue = communityData.platform || '';
    const platformOnRemoteValue = communityData.platform_on_remote || '';
    const urlValue = communityData.url || '';
    const tagsValue = communityData.tags || '';
    const languagesValue = communityData.languages || '';
    const descriptionValue = communityData.description || '';
    const isCustomDescription = communityData.is_custom_description || '';
    const privateRoleIdValue = communityData.private_role_id || '';
    const privateChannelIdValue = communityData.private_channel_id || '';
    const eventsURLValue = communityData.events_url || '';
    const communityConfigurator = communityData.community_configurator || '';

    let formOptions = '';
    let formCommunityConfiguration = '';

    if (communityType === 'event') {
        formOptions = `
        <option ${platformValue === 'DISCORD' ? 'selected' : ''}>Discord</option>
        <option ${platformValue === 'JSON' ? 'selected' : ''}>JSON</option>
        <option ${platformValue === 'ICS' ? 'selected' : ''}>ICS</option>
        <option ${platformValue === 'JSON_COMMUNITY_EVENT' ? 'selected' : ''}>JSON Community Event</option>
        `

        if (platformValue === 'DISCORD' && !platformOnRemoteValue) {
            formCommunityConfiguration = `
            <p style='font-size: 150%;'>Configuration</p>
            <div class="field">
                <label class="label">Private Role ID</label>
                <div class="control">
                    <input name="private_role_id" class="input" type="text" value="${privateRoleIdValue}" placeholder="Private Role ID">
                </div>
            </div>
            <div class="field">
                <label class="label">Private Channel ID</label>
                <div class="control">
                    <input name="private_channel_id" class="input" type="text" value="${privateChannelIdValue}" placeholder="Private Channel ID">
                </div>
            </div>`
        } else if (platformValue === 'JSON') {
            formCommunityConfiguration = `
            <div class="field">
                <label class="label">Server URL</label>
                <div class="control">
                    <input name="events_url" class="input" type="text" value="${eventsURLValue}" placeholder="Server URL">
                </div>
            </div>
            `
        } else if (platformValue === 'ICS') {
            formCommunityConfiguration = `
            <div class="field">
                <label class="label">Feed URL</label>
                <div class="control">
                    <input name="events_url" class="input" type="text" value="${eventsURLValue}" placeholder="Feed URL">
                </div>
            </div>
            `
        } else if (platformValue === 'JSON_COMMUNITY_EVENT') {
            try {
                const local_response = await fetch(`/v2/communities`, {
                    credentials: 'include'
                });
                if (!local_response.ok) {
                    throw new Error(`Failed to fetch community data: ${local_response.statusText}`);
                }
                local_communities = await local_response.json();
            } catch (error) {
                console.error("Error fetching community data:", error);
            }
            try {
                const remote_response = await fetch(`${eventsURLValue.replace(/\/+$/, '')}/v2/communities`);
                if (!remote_response.ok) {
                    throw new Error(`Failed to fetch community data: ${remote_response.statusText}`);
                }
                remote_communities = await remote_response.json();
            } catch (error) {
                console.error("Error fetching community data:", error);
            }
            formCommunityConfiguration = `
            <div class="field">
                <label class="label">Server URL</label>
                <div class="control">
                    <input name="events_url" class="input" type="text" value="${eventsURLValue}" placeholder="Server URL">
                </div>
                ${
                    eventsURLValue
                        ? `
                            <label class="label">Remote communities</label>
                            <p class="help">Select from this list all communities you want to follow.</p>
                            <div class="community-list">
                            ${remote_communities
                                .filter(c => c.configured === true && c.enabled === true && c.public === true && (c.platform == 'DISCORD' || c.platform == 'JSON'))
                                .map(c => {
                                    const alreadyLocal = local_communities.some(lc => lc.external_id === c.external_id && lc.configured === true); // TODO: Update this code to match on external_id + platform instead
                                    return `
                                        <label class="box cursor-pointer" style="display: block; ${alreadyLocal ? 'background-color: #f5f5f5; color: #999;' : ''}">
                                            <div class="columns is-vcentered">
                                                <div class="column py-0 is-1">
                                                    <input
                                                        type="checkbox"
                                                        name="selected_community_external_ids"
                                                        value="${c.id}"
                                                        class="mr-2"
                                                        ${alreadyLocal ? 'disabled' : ''}
                                                    >
                                                </div>
                                                <div class="column py-0">
                                                    <div class="columns m-0">
                                                        <div class="column py-0 is-one-third is-align-content-center">
                                                            <img src="${c.icon || 'https://cdn.alicorn.network/resonite-communities.com/community_discord_placeholder.png'}" alt="Community logo">
                                                        </div>
                                                        <div class="column">
                                                            <div class="columns m-0 is-flex-direction-column is-justify-content-space-between" style="height: 100%;">
                                                                <strong>${c.name}</strong><br>
                                                                <span class="has-text-grey">${c.description || 'No description available'}</span><br>
                                                                <small><strong>ID:</strong> ${c.id}</small><br>
                                                                ${alreadyLocal ? '<small class="has-text-warning">Already configured locally</small>' : ''}
                                                            </div>
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>
                                        </label>
                                    `;
                                }).join('')}
                            </div>
                        `
                        : ''
                }
            </div>
            `;
        }
    } else if (communityType === 'stream') {
        formOptions = `
        <option ${platformValue === 'Twitch' ? 'selected' : ''}>Twitch</option>
        `
    }

    if (isCustomDescription === true) {
        descriptionHelp = `
        <p class="help">This is the overwritten community description from Discord. You can reset the description to the default Discord description.</p>
        <fieldset>
        <div>
            <input type="checkbox" id="resetDescription" name="resetDescription" />
            <label for="resetDescription">Reset Description</label>
        </div>
        </fieldset>
        `
    } else {
        descriptionHelp = `
        <p class="help">This is the default description set from Discord, any update to this description can be reset later.</p>
        `
    }
    descriptionField = `
    <div class="field">
        <label class="label">Description</label>
        <div class="control">
            <textarea name="description" class="textarea" placeholder="Description">${descriptionValue}</textarea>
        </div>
        ${descriptionHelp}
    </div>
    `

    tagsField = `
    <div class="field">
        <label class="label">Tags</label>
        <div class="control">
            <input name="tags" class="input" type="text" value="${tagsValue}" placeholder="Tags (comma-separated)">
        </div>
        <p class="help">Tags are separated with a comma.</p>
    </div>
    `

    languagesField = `
    <div class="field">
        <label class="label">Languages</label>
        <div class="control">
            <input name="languages" class="input" type="text" value="${languagesValue}" placeholder="Languages (comma-separated)">
        </div>
        <p class="help">Code are in <a href='https://en.wikipedia.org/wiki/List_of_ISO_639_language_codes'>ISO 639-1 Code</a> format, separated with a coma. The language on the most left is used as default for events without language set.</p>
    </div>
    `

    urlField = `
    <div class="field">
        <label class="label">URL</label>
        <div class="control">
            <input name="url" class="input" type="text" value="${urlValue}" placeholder="Community URL">
        </div>
    </div>
    `

    if (platformValue == 'JSON_COMMUNITY_EVENT') {
        urlField = ``
        tagsField = ``
        languagesField = ``
        descriptionField = ``
    }

    return `
        <div class="field">
            <label class="label">Name</label>
            <div class="control">
                <input name="name" class="input" type="text" value="${nameValue}" placeholder="Community Name">
            </div>
        </div>
        <div class="field">
            <label class="label">Platform ID</label>
            <div class="control">
                <input name="external_id" class="input" type="text" value="${platformIdValue}" placeholder="Platform ID">
            </div>
        </div>
        <div class="field">
            <label class="label">Platform</label>
            <div class="control">
                <div class="select">
                    <select name="platform">
                        ${formOptions}
                    </select>
                </div>
            </div>
        </div>
        ${urlField}
        ${tagsField}
        ${languagesField}
        ${descriptionField}
        ${formCommunityConfiguration}
    `;
}

async function getCommunityInfo(communityId = null, communityType = null) {
    let communityData = {};
    try {
        const response = await fetch(`/v2/admin/communities/${communityId}`, {
            credentials: 'include'
        });

        if (!response.ok) {
            throw new Error(`Failed to fetch community info: ${response.statusText}`);
        }

        communityData = await response.json();
    } catch (error) {
        console.error("Error fetching community info:", error);
    }

    let formCommunityConfiguration = '';

    if (communityType === 'event') {
        formCommunityConfiguration = `
        <p><strong>Private Role ID:</strong> ${communityData.private_role_id || 'N/A'}</p>
        <p><strong>Private Channel ID:</strong> ${communityData.private_channel_id || 'N/A'}</p>
        `
    } else if (communityType === 'stream') {
    }

    return `
        <p><strong>Name:</strong> ${communityData.name || 'N/A'}</p>
        <p><strong>Platform ID:</strong> ${communityData.external_id || 'N/A'}</p>
        <p><strong>Platform:</strong> ${communityData.platform || 'N/A'}</p>
        <p><strong>URL:</strong> <a href="${communityData.url || '#'}" target="_blank">${communityData.url || 'N/A'}</a></p>
        <p><strong>Tags:</strong> ${communityData.tags || 'N/A'}</p>
        <p><strong>Languages:</strong> ${communityData.languages || 'N/A'}</p>
        <p><strong>Description:</strong> ${communityData.description || 'N/A'}</p>
        ${formCommunityConfiguration}
    `;
}
