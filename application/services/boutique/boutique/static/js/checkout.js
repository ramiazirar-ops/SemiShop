(function () {
  'use strict';

  var MESSAGE_RESEAU = 'Service indisponible. Verifiez que la stack est demarree.';
  var MESSAGE_ADRESSE = 'Renseignez au minimum le nom, l adresse, le code postal et la ville.';
  var MESSAGE_REFUS = 'Le paiement a ete refuse. La commande reste en attente de paiement.';

  var HTML_PAIEMENT =
    '<div class="ns-deux-cols">' +
    '<form class="ns-panneau" id="form-paiement">' +
    '<h2>Paiement</h2>' +
    '<div class="ns-alerte ns-alerte--info" role="note">Paiement simule : aucune transaction bancaire reelle n\'est effectuee.</div>' +
    '<fieldset style="border:none;padding:0;margin:0 0 16px">' +
    '<legend class="ns-field__label">Moyen de paiement</legend>' +
    '<label class="ns-rangee"><input type="radio" name="moyen" value="CB" checked>Carte bancaire</label>' +
    '<label class="ns-rangee"><input type="radio" name="moyen" value="VIREMENT">Virement</label>' +
    '</fieldset>' +
    '<div id="bloc-carte">' +
    '<div class="ns-field"><label class="ns-field__label" for="cb-num">Numero de carte</label>' +
    '<input id="cb-num" class="ns-input" inputmode="numeric" placeholder="0000 0000 0000 0000" autocomplete="cc-number"></div>' +
    '<div class="ns-deux-cols">' +
    '<div class="ns-field"><label class="ns-field__label" for="cb-exp">Expiration (MM/AA)</label>' +
    '<input id="cb-exp" class="ns-input" placeholder="MM/AA" autocomplete="cc-exp"></div>' +
    '<div class="ns-field"><label class="ns-field__label" for="cb-cvc">CVC</label>' +
    '<input id="cb-cvc" class="ns-input" inputmode="numeric" placeholder="123" autocomplete="cc-csc"></div>' +
    '</div>' +
    '</div>' +
    '<div class="ns-actions-fin ns-mt-6">' +
    '<button type="button" class="ns-btn ns-btn--secondaire" id="btn-retour-recap">Retour</button>' +
    '<button type="submit" class="ns-btn ns-btn--primaire" id="btn-payer">Payer</button>' +
    '</div>' +
    '</form>' +
    '<div class="ns-panneau">' +
    '<h2>Recapitulatif</h2>' +
    '<ul class="ns-totaux">' +
    '<li><span id="paiement-nb"></span><span id="paiement-ht"></span></li>' +
    '<li><span>TVA</span><span id="paiement-tva"></span></li>' +
    '<li class="ns-totaux__ttc"><span>Total TTC</span><span id="paiement-ttc"></span></li>' +
    '</ul>' +
    '<p class="ns-field__hint ns-mt-6" id="paiement-reference"></p>' +
    '</div>' +
    '</div>';

  var HTML_CONFIRMATION =
    '<div class="ns-panneau">' +
    '<div class="ns-alerte ns-alerte--succes" role="status">Merci, votre commande est confirmee.</div>' +
    '<h2 id="confirmation-titre"></h2>' +
    '<p>Un recapitulatif est disponible dans votre espace "Mes commandes".</p>' +
    '<ul class="ns-totaux" style="max-width:360px">' +
    '<li><span>Montant HT</span><span id="confirmation-ht"></span></li>' +
    '<li class="ns-totaux__ttc"><span>Total TTC</span><span id="confirmation-ttc"></span></li>' +
    '</ul>' +
    '<div class="ns-actions-fin ns-mt-6">' +
    '<a href="/catalogue" class="ns-btn ns-btn--secondaire">Continuer mes achats</a>' +
    '<a href="/mes-commandes" class="ns-btn ns-btn--primaire" id="lien-commande">Voir ma commande</a>' +
    '</div>' +
    '</div>';

  var modeleAdresse = null;

  var etat = {
    etape: 0,
    panier: null,
    commande: null,
    moyen: 'CB',
    traitement: false,
    adresse: { nom: '', prenom: '', ligne: '', codePostal: '', ville: '', pays: 'France' }
  };

  function el(id) {
    return document.getElementById(id);
  }

  function formatEuro(montant) {
    var n = Number(montant);
    if (!isFinite(n)) return '-';
    return n.toLocaleString('fr-FR', { style: 'currency', currency: 'EUR' });
  }

  function lireCookie(nom) {
    var parties = document.cookie.split('; ');
    for (var i = 0; i < parties.length; i += 1) {
      var morceau = parties[i].split('=');
      if (morceau[0] === nom) return decodeURIComponent(morceau.slice(1).join('='));
    }
    return null;
  }

  function effacerSession() {
    document.cookie = 'semishop_token=; Path=/; Max-Age=0';
    document.cookie = 'semishop_role=; Path=/; Max-Age=0';
  }

  // Appel de l'API : renvoie une promesse du corps JSON ou rejette avec {message}.
  function appeler(methode, chemin, corps) {
    var entetes = { Accept: 'application/json' };
    var jeton = lireCookie('semishop_token');
    if (jeton) entetes.Authorization = 'Bearer ' + jeton;
    var options = { method: methode, headers: entetes };
    if (corps !== undefined) {
      entetes['Content-Type'] = 'application/json';
      options.body = JSON.stringify(corps);
    }
    return fetch('/api' + chemin, options).then(
      function (reponse) {
        if (reponse.status === 204) return null;
        return reponse.text().then(function (texte) {
          var donnees = null;
          if (texte) {
            try {
              donnees = JSON.parse(texte);
            } catch (e) {
              donnees = texte;
            }
          }
          if (!reponse.ok) {
            if (reponse.status === 401) effacerSession();
            var message = (donnees && donnees.message) || 'Erreur ' + reponse.status + '.';
            throw { message: message };
          }
          return donnees;
        });
      },
      function () {
        throw { message: MESSAGE_RESEAU };
      }
    );
  }

  function lignes() {
    return (etat.panier && etat.panier.lignes) || [];
  }

  function nbArticles() {
    return lignes().reduce(function (acc, l) {
      return acc + Number(l.quantite || 0);
    }, 0);
  }

  function totalTtc() {
    if (etat.commande && etat.commande.montantTtc != null) return Number(etat.commande.montantTtc);
    if (etat.panier && etat.panier.montantTtc != null) return Number(etat.panier.montantTtc);
    return lignes().reduce(function (acc, l) {
      return acc + Number(l.prixUnitaireHt) * 1.2 * Number(l.quantite || 0);
    }, 0);
  }

  function totalHt() {
    if (etat.panier && etat.panier.montantHt != null) return Number(etat.panier.montantHt);
    return lignes().reduce(function (acc, l) {
      return acc + Number(l.prixUnitaireHt) * Number(l.quantite);
    }, 0);
  }

  function afficherErreur(message) {
    var zone = el('zone-alerte');
    zone.innerHTML = '';
    if (!message) return;
    var alerte = document.createElement('div');
    alerte.className = 'ns-alerte ns-alerte--erreur';
    alerte.setAttribute('role', 'alert');
    alerte.textContent = message;
    zone.appendChild(alerte);
  }

  function afficherStepper() {
    var etapes = el('stepper').children;
    for (var i = 0; i < etapes.length; i += 1) {
      var classe = 'ns-stepper__etape';
      if (i < etat.etape) classe += ' ns-stepper__etape--fait';
      else if (i === etat.etape) classe += ' ns-stepper__etape--actif';
      etapes[i].className = classe;
      if (i === etat.etape) etapes[i].setAttribute('aria-current', 'step');
      else etapes[i].removeAttribute('aria-current');
    }
  }

  function remplirPaiement() {
    if (!el('btn-payer')) return;
    var ht = totalHt();
    var ttc = totalTtc();
    el('paiement-nb').textContent = nbArticles() + ' article(s)';
    el('paiement-ht').textContent = formatEuro(ht);
    el('paiement-tva').textContent = formatEuro(ttc - ht);
    el('paiement-ttc').textContent = formatEuro(ttc);
    var reference = etat.commande && etat.commande.reference;
    el('paiement-reference').textContent = reference ? 'Commande : ' + reference : '';
    el('paiement-reference').style.display = reference ? '' : 'none';
    el('btn-payer').textContent = etat.traitement ? 'Paiement...' : 'Payer ' + formatEuro(ttc);
  }

  function remplirConfirmation() {
    var commande = etat.commande;
    el('confirmation-titre').textContent = 'Commande ' + commande.reference;
    el('confirmation-ht').textContent = formatEuro(commande.montantHt != null ? commande.montantHt : totalHt());
    el('confirmation-ttc').textContent = formatEuro(commande.montantTtc != null ? commande.montantTtc : totalTtc());
    el('lien-commande').setAttribute('href', '/mes-commandes/' + encodeURIComponent(commande.reference));
  }

  function remplirRecap() {
    if (!el('btn-creer-commande')) return;
    var a = etat.adresse;
    el('recap-livraison').textContent =
      'Livraison a : ' + a.prenom + ' ' + a.nom + ', ' + a.ligne + ', ' + a.codePostal + ' ' + a.ville;
    el('btn-creer-commande').textContent = etat.traitement ? 'Validation...' : 'Continuer vers le paiement';
    el('btn-creer-commande').disabled = etat.traitement || !lignes().length;
    el('btn-retour-adresse').disabled = etat.traitement;
  }

  function creerSection(numero, html) {
    var section = document.createElement('section');
    section.setAttribute('data-etape', String(numero));
    section.innerHTML = html;
    return section;
  }

  function creerEtape(numero) {
    if (numero === 0) return modeleAdresse.cloneNode(true);
    if (numero === 1) return el('modele-recap').content.firstElementChild.cloneNode(true);
    if (numero === 2) return creerSection(2, HTML_PAIEMENT);
    return creerSection(3, HTML_CONFIRMATION);
  }

  function lierAdresse() {
    var a = etat.adresse;
    el('ad-prenom').value = a.prenom;
    el('ad-nom').value = a.nom;
    el('ad-l1').value = a.ligne;
    el('ad-cp').value = a.codePostal;
    el('ad-ville').value = a.ville;
    el('ad-pays').value = a.pays;
    el('form-adresse').addEventListener('submit', validerAdresse);
  }

  function lierRecap() {
    el('btn-retour-adresse').addEventListener('click', function () {
      allerEtape(0);
    });
    el('btn-creer-commande').addEventListener('click', creerCommande);
  }

  function lierPaiement() {
    el('form-paiement').addEventListener('submit', payer);
    el('btn-retour-recap').addEventListener('click', function () {
      allerEtape(1);
    });
    var radios = document.querySelectorAll('input[name="moyen"]');
    for (var i = 0; i < radios.length; i += 1) {
      radios[i].checked = radios[i].value === etat.moyen;
      radios[i].addEventListener('change', choisirMoyen);
    }
    el('bloc-carte').style.display = etat.moyen === 'CB' ? '' : 'none';
  }

  function afficher() {
    var courante = document.querySelector('[data-etape]');
    courante.parentNode.replaceChild(creerEtape(etat.etape), courante);
    afficherStepper();
    if (etat.etape === 0) lierAdresse();
    if (etat.etape === 1) {
      lierRecap();
      remplirRecap();
    }
    if (etat.etape === 2) {
      lierPaiement();
      remplirPaiement();
    }
    if (etat.etape === 3) remplirConfirmation();
  }

  function allerEtape(numero) {
    etat.etape = numero;
    afficher();
  }

  function validerAdresse(evt) {
    evt.preventDefault();
    etat.adresse = {
      prenom: el('ad-prenom').value,
      nom: el('ad-nom').value,
      ligne: el('ad-l1').value,
      codePostal: el('ad-cp').value,
      ville: el('ad-ville').value,
      pays: el('ad-pays').value
    };
    var a = etat.adresse;
    if (!a.nom || !a.ligne || !a.codePostal || !a.ville) {
      afficherErreur(MESSAGE_ADRESSE);
      return;
    }
    afficherErreur(null);
    allerEtape(1);
  }

  function rechargerPanier() {
    return appeler('GET', '/panier').then(
      function (panier) {
        etat.panier = panier;
      },
      function () {
        etat.panier = null;
      }
    );
  }

  function creerCommande() {
    etat.traitement = true;
    afficherErreur(null);
    remplirRecap();
    appeler('POST', '/commandes', {})
      .then(function (commande) {
        etat.commande = commande;
        return rechargerPanier();
      })
      .then(function () {
        etat.traitement = false;
        allerEtape(2);
      })
      .catch(function (erreur) {
        etat.traitement = false;
        afficherErreur(erreur.message);
        remplirRecap();
      });
  }

  function statutPaiement(reponse) {
    if (!reponse) return '';
    return (
      reponse.statutPaiement ||
      (reponse.commande && reponse.commande.statut) ||
      reponse.statut ||
      (reponse.paiement && reponse.paiement.statut) ||
      ''
    );
  }

  function payer(evt) {
    evt.preventDefault();
    if (!etat.commande || !etat.commande.reference) return;
    etat.traitement = true;
    afficherErreur(null);
    remplirPaiement();
    var chemin = '/commandes/' + encodeURIComponent(etat.commande.reference) + '/paiement';
    appeler('POST', chemin, { moyen: etat.moyen })
      .then(function (reponse) {
        etat.traitement = false;
        var statut = String(statutPaiement(reponse)).toUpperCase();
        if (statut === 'PAYEE' || statut === 'ACCEPTE') {
          etat.commande = Object.assign({}, etat.commande, reponse, { statut: 'PAYEE' });
          allerEtape(3);
        } else {
          afficherErreur(MESSAGE_REFUS);
          remplirPaiement();
        }
      })
      .catch(function (erreur) {
        etat.traitement = false;
        afficherErreur(erreur.message);
        remplirPaiement();
      });
  }

  function choisirMoyen(evt) {
    etat.moyen = evt.target.value;
    el('bloc-carte').style.display = etat.moyen === 'CB' ? '' : 'none';
  }

  function init() {
    var donnees = JSON.parse(el('donnees-checkout').textContent);
    etat.panier = donnees;
    if (donnees.prenom) etat.adresse.prenom = donnees.prenom;
    if (donnees.nom) etat.adresse.nom = donnees.nom;
    modeleAdresse = document.querySelector('[data-etape]').cloneNode(true);
    lierAdresse();
    afficherStepper();

    if (!lignes().length) {
      window.setTimeout(function () {
        if (!etat.commande) window.location.href = '/panier';
      }, 400);
    }
  }

  document.addEventListener('DOMContentLoaded', init);
})();
