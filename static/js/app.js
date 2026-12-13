(function () {
  function $(id) {
    return document.getElementById(id);
  }

  function getCookie(name) {
    var value = '; ' + document.cookie;
    var parts = value.split('; ' + name + '=');
    if (parts.length === 2) return decodeURIComponent(parts.pop().split(';').shift());
    return '';
  }

  var toastTimer = null;
  function showToast(msg) {
    var t = $('toast');
    if (!t) return;
    t.textContent = msg;
    t.classList.remove('hidden');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      t.classList.add('hidden');
    }, 2600);
  }
  window.FinSkoolToast = showToast;

  // Drawer & modal helpers
  function openCartDrawer(open) {
    var drawer = $('cartDrawer');
    var scrim = $('scrim');
    if (!drawer || !scrim) return;
    if (open) {
      drawer.classList.remove('translate-x-full');
      drawer.setAttribute('aria-hidden', 'false');
      scrim.classList.remove('hidden');
    } else {
      drawer.classList.add('translate-x-full');
      drawer.setAttribute('aria-hidden', 'true');
      scrim.classList.add('hidden');
    }
  }

  function openModal(id) {
    var modal = $(id);
    var scrim = $('scrim');
    if (!modal || !scrim) return;
    modal.classList.remove('hidden');
    scrim.classList.remove('hidden');
  }

  function closeAllOverlays() {
    openCartDrawer(false);
    ['loginModal', 'playerModal'].forEach(function (id) {
      var el = $(id);
      if (el) el.classList.add('hidden');
    });
    var scrim = $('scrim');
    if (scrim) scrim.classList.add('hidden');
    var menu = $('acctMenu');
    if (menu) menu.classList.add('hidden');
    var video = $('playerVideo');
    if (video) {
      video.pause();
      video.removeAttribute('src');
    }
    var frame = $('playerFrame');
    if (frame) {
      frame.src = '';
    }
    activeProgressUrl = null;
  }

  var activeProgressUrl = null;
  var lastSyncedSecond = 0;

  function sendProgress(progressUrl, payload) {
    if (!progressUrl) return Promise.resolve(null);
    var body = new URLSearchParams();
    Object.keys(payload).forEach(function (k) {
      body.set(k, String(payload[k]));
    });
    return fetch(progressUrl, {
      method: 'POST',
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
        'X-CSRFToken': getCookie('csrftoken'),
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: body.toString(),
    }).then(function (r) {
      return r.json();
    });
  }

  function updateCompleteButton(completed) {
    var btn = $('markCompleteBtn');
    if (!btn) return;
    btn.classList.remove('hidden');
    btn.textContent = completed ? 'Completed \u2713' : 'Mark as completed';
    btn.className = completed
      ? 'rounded-full bg-emerald-500 text-white font-bold px-4 py-1.5 text-xs transition'
      : 'rounded-full bg-brand-lime hover:brightness-95 text-slate-900 font-bold px-4 py-1.5 text-xs transition';
  }

  function openLessonPlayer(lessonId) {
    fetch('/library/player/' + lessonId + '/', {
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
    })
      .then(function (r) {
        return r.json().then(function (d) {
          return { status: r.status, data: d };
        });
      })
      .then(function (res) {
        if (res.status === 401) {
          window.openAuthModal('in');
          return;
        }
        if (!res.data.ok) {
          showToast(res.data.error || 'Unable to play lesson.');
          return;
        }
        var l = res.data.lesson;
        var prog = res.data.progress || { watched_seconds: 0, completed: false };
        activeProgressUrl = res.data.progress_url;
        lastSyncedSecond = prog.watched_seconds || 0;

        if ($('playerTitle')) $('playerTitle').textContent = l.title;
        if ($('playerCourseBadge')) $('playerCourseBadge').textContent = l.course_name;
        if ($('playerMeta')) $('playerMeta').textContent = l.course_name + ' \u00b7 ' + l.duration_minutes + ' min';

        var video = $('playerVideo');
        var frame = $('playerFrame');
        var phChart = $('playerPlaceholderChart');
        var phCopy = $('playerPlaceholderCopy');

        if (video) {
          video.classList.add('hidden');
          video.pause();
          video.removeAttribute('src');
        }
        if (frame) {
          frame.classList.add('hidden');
          frame.src = '';
        }
        if (phChart) phChart.classList.add('hidden');
        if (phCopy) phCopy.classList.add('hidden');

        if ((l.source_type === 'file' || l.source_type === 'direct_url') && l.stream_url && video) {
          video.src = l.stream_url;
          video.classList.remove('hidden');
          video.onloadedmetadata = function () {
            if (prog.watched_seconds && prog.watched_seconds < (video.duration || 1e9)) {
              video.currentTime = prog.watched_seconds;
            }
          };
          video.ontimeupdate = function () {
            var sec = Math.floor(video.currentTime || 0);
            if (Math.abs(sec - lastSyncedSecond) >= 10) {
              lastSyncedSecond = sec;
              sendProgress(activeProgressUrl, { watched_seconds: sec });
            }
          };
          video.onended = function () {
            var sec = Math.floor(video.duration || video.currentTime || 0);
            sendProgress(activeProgressUrl, { watched_seconds: sec, completed: 'true' }).then(function (d) {
              if (d && d.ok) updateCompleteButton(d.completed);
            });
          };
        } else if (l.source_type === 'embed' && l.embed_url && frame) {
          frame.src = l.embed_url;
          frame.classList.remove('hidden');
        } else {
          if (phChart) {
            phChart.classList.remove('hidden');
            if (window.FinSkoolCharts) {
              phChart.innerHTML = window.FinSkoolCharts.render(
                l.chart_seed,
                l.chart_kind,
                '#FFFFFF',
                '#0E7770',
                320,
                180,
                '#B4F03D'
              );
            }
          }
          if (phCopy) phCopy.classList.remove('hidden');
        }

        updateCompleteButton(prog.completed);
        openModal('playerModal');
      })
      .catch(function () {
        showToast('Could not load video player.');
      });
  }

  window.FinSkoolUI = {
    openCartDrawer: openCartDrawer,
    openModal: openModal,
    closeAllOverlays: closeAllOverlays,
    getCookie: getCookie,
  };

  // Auth modal state & submission
  var authMode = 'in';
  function setAuthMode(mode) {
    authMode = mode;
    var tabIn = $('tabIn');
    var tabUp = $('tabUp');
    var nameRow = $('nameRow');
    var submitBtn = $('authSubmitBtn');
    var title = $('lmTitle');
    var pass = $('aPass');
    var err = $('aErr');
    if (!tabIn || !tabUp) return;

    var isIn = mode === 'in';
    tabIn.setAttribute('aria-pressed', isIn ? 'true' : 'false');
    tabUp.setAttribute('aria-pressed', !isIn ? 'true' : 'false');
    tabIn.className = isIn
      ? 'flex-1 py-2 rounded-lg text-sm font-semibold bg-brand-teal text-white transition'
      : 'flex-1 py-2 rounded-lg text-sm font-semibold text-slate-600 hover:text-slate-900 transition';
    tabUp.className = !isIn
      ? 'flex-1 py-2 rounded-lg text-sm font-semibold bg-brand-teal text-white transition'
      : 'flex-1 py-2 rounded-lg text-sm font-semibold text-slate-600 hover:text-slate-900 transition';

    if (nameRow) nameRow.classList.toggle('hidden', isIn);
    if (submitBtn) submitBtn.textContent = isIn ? 'Log in' : 'Create account';
    if (title) title.textContent = isIn ? 'Welcome back' : 'Join TheFinSkool';
    if (pass) pass.autocomplete = isIn ? 'current-password' : 'new-password';
    if (err) err.textContent = '';
  }
  window.openAuthModal = function (mode) {
    setAuthMode(mode || 'in');
    openModal('loginModal');
    var em = $('aEmail');
    if (em) em.focus();
  };

  // Live catalog filtering (course rail + search input)
  var activeCourse = window.FINSKOOL_INITIAL_COURSE || 'all';
  var searchTimer = null;

  function fetchCatalog(courseSlug, query) {
    activeCourse = courseSlug || 'all';
    var url = '/?course=' + encodeURIComponent(activeCourse);
    if (query) url += '&q=' + encodeURIComponent(query);

    var browserUrl = '/';
    var params = new URLSearchParams();
    if (activeCourse !== 'all') params.set('course', activeCourse);
    if (query) params.set('q', query);
    if (params.toString()) browserUrl += '?' + params.toString();

    fetch(url + '&partial=1', {
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
    })
      .then(function (r) {
        return r.json();
      })
      .then(function (data) {
        var rail = $('courseRailContainer');
        var grid = $('lessonGridContainer');
        if (rail && data.rail_html !== undefined) rail.innerHTML = data.rail_html;
        if (grid && data.grid_html !== undefined) {
          grid.innerHTML = data.grid_html;
          if (window.FinSkoolCharts) window.FinSkoolCharts.hydrate(grid);
        }
        if (window.history && window.history.replaceState) {
          window.history.replaceState({}, '', browserUrl + (window.location.hash || ''));
        }
      })
      .catch(function () {
        window.location.href = browserUrl;
      });
  }
  window.FinSkoolRefreshCatalog = function () {
    var qEl = $('catalogSearch');
    fetchCatalog(activeCourse, qEl ? qEl.value.trim() : '');
  };

  function applyCartResponse(data, openAfter) {
    var badge = $('cartCountBadge');
    var inner = $('cartDrawerInner');
    if (badge && data.cart_count !== undefined) badge.textContent = data.cart_count;
    if (inner && data.drawer_html !== undefined) inner.innerHTML = data.drawer_html;
    if (data.message) showToast(data.message);
    if (openAfter) openCartDrawer(true);
    if (window.location.pathname === '/' && window.FinSkoolRefreshCatalog) {
      window.FinSkoolRefreshCatalog();
    }
  }

  function postCartAction(url, openAfter) {
    fetch(url, {
      method: 'POST',
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
        'X-CSRFToken': getCookie('csrftoken'),
      },
    })
      .then(function (r) {
        return r.json();
      })
      .then(function (data) {
        if (data.ok) applyCartResponse(data, openAfter);
      })
      .catch(function () {
        showToast('Could not update cart. Please try again.');
      });
  }

  document.addEventListener('DOMContentLoaded', function () {
    var cartBtn = $('cartBtn');
    var closeCart = $('closeCart');
    var scrim = $('scrim');
    var loginBtn = $('loginBtn');
    var acctBtn = $('acctBtn');
    var acctMenu = $('acctMenu');
    var authCancel = $('authCancelBtn');
    var closePlayer = $('closePlayerBtn');
    var tabIn = $('tabIn');
    var tabUp = $('tabUp');
    var authForm = $('authForm');
    var searchInput = $('catalogSearch');

    if (cartBtn) cartBtn.addEventListener('click', function () { openCartDrawer(true); });
    if (closeCart) closeCart.addEventListener('click', closeAllOverlays);
    if (scrim) scrim.addEventListener('click', closeAllOverlays);
    if (authCancel) authCancel.addEventListener('click', closeAllOverlays);
    if (closePlayer) closePlayer.addEventListener('click', closeAllOverlays);

    if (loginBtn) {
      loginBtn.addEventListener('click', function () {
        window.openAuthModal('in');
      });
    }

    if (acctBtn && acctMenu) {
      acctBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        var hidden = acctMenu.classList.toggle('hidden');
        acctBtn.setAttribute('aria-expanded', String(!hidden));
      });
    }

    if (tabIn) tabIn.addEventListener('click', function () { setAuthMode('in'); });
    if (tabUp) tabUp.addEventListener('click', function () { setAuthMode('up'); });

    if (authForm) {
      authForm.addEventListener('submit', function (e) {
        e.preventDefault();
        var err = $('aErr');
        var endpoint = authMode === 'in' ? authForm.dataset.loginUrl : authForm.dataset.registerUrl;
        var body = new URLSearchParams();
        body.set('email', ($('aEmail').value || '').trim());
        body.set('password', $('aPass').value || '');
        if (authMode === 'up') {
          body.set('full_name', ($('aName').value || '').trim());
        }

        fetch(endpoint, {
          method: 'POST',
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': getCookie('csrftoken'),
            'Content-Type': 'application/x-www-form-urlencoded',
          },
          body: body.toString(),
        })
          .then(function (r) {
            return r.json().then(function (d) {
              return { status: r.status, data: d };
            });
          })
          .then(function (res) {
            if (!res.data.ok) {
              if (err) err.textContent = res.data.error || 'Authentication failed.';
              return;
            }
            window.location.reload();
          })
          .catch(function () {
            if (err) err.textContent = 'Network error. Please try again.';
          });
      });
    }

    if (searchInput) {
      searchInput.addEventListener('input', function () {
        clearTimeout(searchTimer);
        var qVal = searchInput.value.trim();
        searchTimer = setTimeout(function () {
          if (window.location.pathname === '/') {
            fetchCatalog(activeCourse, qVal);
          }
        }, 180);
      });
      searchInput.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && window.location.pathname !== '/') {
          window.location.href = '/?q=' + encodeURIComponent(searchInput.value.trim());
        }
      });
    }

    document.addEventListener('click', function (e) {
      if (acctMenu && !e.target.closest('#acctWrapper')) {
        acctMenu.classList.add('hidden');
      }
      var courseBtn = e.target.closest('[data-course-filter]');
      if (courseBtn && window.location.pathname === '/') {
        e.preventDefault();
        var qVal = searchInput ? searchInput.value.trim() : '';
        fetchCatalog(courseBtn.dataset.courseFilter, qVal);
        return;
      }

      var toggleBtn = e.target.closest('[data-toggle-cart]');
      if (toggleBtn) {
        e.preventDefault();
        postCartAction('/cart/toggle/' + toggleBtn.dataset.toggleCart + '/', false);
        return;
      }

      var addCourseBtn = e.target.closest('[data-add-course]');
      if (addCourseBtn) {
        e.preventDefault();
        postCartAction('/cart/add-course/' + encodeURIComponent(addCourseBtn.dataset.addCourse) + '/', true);
        return;
      }

      var removeBtn = e.target.closest('[data-remove-cart]');
      if (removeBtn) {
        e.preventDefault();
        postCartAction('/cart/remove/' + removeBtn.dataset.removeCart + '/', false);
        return;
      }

      var watchBtn = e.target.closest('[data-watch-lesson]');
      if (watchBtn) {
        e.preventDefault();
        openLessonPlayer(watchBtn.dataset.watchLesson);
        return;
      }

      var completeBtn = e.target.closest('#markCompleteBtn');
      if (completeBtn && activeProgressUrl) {
        e.preventDefault();
        sendProgress(activeProgressUrl, { toggle_complete: '1' }).then(function (d) {
          if (d && d.ok) {
            updateCompleteButton(d.completed);
            showToast(d.completed ? 'Marked as completed' : 'Marked as in progress');
          }
        });
      }
    });

    document.addEventListener('submit', function (e) {
      var checkoutForm = e.target.closest('#checkoutForm');
      if (!checkoutForm) return;
      e.preventDefault();
      var emailInput = checkoutForm.querySelector('[name="receipt_email"]');
      var body = new URLSearchParams();
      if (emailInput) body.set('receipt_email', emailInput.value.trim());

      fetch(checkoutForm.dataset.checkoutUrl, {
        method: 'POST',
        headers: {
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': getCookie('csrftoken'),
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: body.toString(),
      })
        .then(function (r) {
          return r.json().then(function (d) {
            return { status: r.status, data: d };
          });
        })
        .then(function (res) {
          if (res.status === 401 && res.data.auth_required) {
            window.openAuthModal('in');
            return;
          }
          if (!res.data.ok) {
            showToast(res.data.error || 'Checkout failed.');
            return;
          }
          showToast(res.data.message || 'Order complete!');
          if (res.data.receipt_url) {
            window.location.href = res.data.receipt_url;
          }
        })
        .catch(function () {
          showToast('Checkout failed. Please try again.');
        });
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeAllOverlays();
    });
  });
})();
