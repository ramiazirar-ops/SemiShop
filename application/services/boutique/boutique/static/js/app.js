(function () {
  'use strict';

  function ready(fn) {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', fn);
    } else {
      fn();
    }
  }

  function initMenu() {
    var bouton = document.querySelector('.ns-burger');
    var nav = document.getElementById('ns-nav');
    if (!bouton || !nav) return;
    bouton.addEventListener('click', function () {
      var ouvert = nav.classList.toggle('ouvert');
      bouton.setAttribute('aria-expanded', ouvert ? 'true' : 'false');
    });
    nav.addEventListener('click', function (evt) {
      if (evt.target.closest('a')) {
        nav.classList.remove('ouvert');
        bouton.setAttribute('aria-expanded', 'false');
      }
    });
  }

  function initConfirmations() {
    document.addEventListener('submit', function (evt) {
      var texte = evt.target.getAttribute('data-confirmation');
      if (texte && !window.confirm(texte)) {
        evt.preventDefault();
      }
    });
  }

  function initSoumissionAuto() {
    document.addEventListener('change', function (evt) {
      var champ = evt.target;
      if (champ.hasAttribute && champ.hasAttribute('data-soumission-auto') && champ.form) {
        champ.form.submit();
      }
    });
  }

  // Rechargement des resultats (catalogue, liste des produits du back-office).
  var numeroRequete = 0;

  function adresseDe(formulaire, extra) {
    var params = new URLSearchParams();
    new FormData(formulaire).forEach(function (valeur, cle) {
      if (valeur !== '' && cle !== 'page') params.append(cle, valeur);
    });
    if (extra) {
      Object.keys(extra).forEach(function (cle) {
        params.set(cle, extra[cle]);
      });
    }
    var requete = params.toString();
    return formulaire.getAttribute('action') + (requete ? '?' + requete : '');
  }

  function remplacerResultats(adresse, defiler) {
    numeroRequete += 1;
    var mien = numeroRequete;
    fetch(adresse, { headers: { Accept: 'text/html' }, credentials: 'same-origin' })
      .then(function (reponse) {
        return reponse.text();
      })
      .then(function (texte) {
        if (mien !== numeroRequete) return;
        var doc = new DOMParser().parseFromString(texte, 'text/html');
        var nouveau = doc.getElementById('resultats');
        var actuel = document.getElementById('resultats');
        if (!nouveau || !actuel) return;
        actuel.innerHTML = nouveau.innerHTML;
        window.history.pushState({}, '', adresse);
        if (defiler) window.scrollTo({ top: 0, behavior: 'smooth' });
      })
      .catch(function () {
        window.location.href = adresse;
      });
  }

  function initRecherche() {
    var formulaire = document.querySelector('form[data-recharge]');
    if (!formulaire) return;
    formulaire.addEventListener('submit', function (evt) {
      evt.preventDefault();
      remplacerResultats(adresseDe(formulaire, { page: '0' }), false);
    });
    formulaire.addEventListener('input', function (evt) {
      if (evt.target.type === 'search') {
        remplacerResultats(adresseDe(formulaire, { page: '0' }), false);
      }
    });
    formulaire.addEventListener('change', function (evt) {
      if (evt.target.type !== 'search') {
        remplacerResultats(adresseDe(formulaire, { page: '0' }), false);
      }
    });
    var zone = document.getElementById('resultats');
    if (!zone) return;
    zone.addEventListener('submit', function (evt) {
      var pagination = evt.target.closest('.ns-pagination');
      if (!pagination) return;
      evt.preventDefault();
      var bouton = evt.submitter;
      var extra = bouton && bouton.name ? { page: bouton.value } : { page: '0' };
      remplacerResultats(adresseDe(evt.target, extra), true);
    });
    window.addEventListener('popstate', function () {
      window.location.reload();
    });
  }

  // Proposition de slug a partir du libelle d'une categorie.
  function slugify(texte) {
    return String(texte)
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/(^-|-$)/g, '');
  }

  function initSlug() {
    var libelle = document.getElementById('c-libelle');
    var slug = document.getElementById('c-slug');
    if (!libelle || !slug) return;
    var manuel = slug.value !== '' && slug.value !== slugify(libelle.value);
    libelle.addEventListener('input', function () {
      if (!manuel) slug.value = slugify(libelle.value);
    });
    slug.addEventListener('input', function () {
      manuel = true;
    });
  }

  ready(function () {
    initMenu();
    initConfirmations();
    initSoumissionAuto();
    initRecherche();
    initSlug();
  });
})();
