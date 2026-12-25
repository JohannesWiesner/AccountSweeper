# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Account Finder contributors
"""Central, locally editable configuration for account discovery and JDM enrichment.

Change the values in this file, not the analysis functions.
No network access here. Search phrases are literal patterns (not regular
expressions); case, punctuation and accents are normalised.
"""

# ----- 1. Search patterns and scoring -----
# Keep category names unchanged; score values can be adjusted.
SCORES = {"Registration completed":85, "Activation/verification":45,
          "Password reset":50, "Login/security":70, "Welcome":25,
          "Order/invoice":25, "Membership/subscription":50, "Privacy/terms":10,
          "Newsletter":5, "Guest order":10, "Account closure reported":65,
          "Deletion requested":30}
ACCOUNT = {"Registration completed", "Activation/verification", "Password reset",
           "Login/security", "Membership/subscription"}
ACTIVE = {"Registration completed", "Login/security"}
# Languages without spaces as word boundaries, e.g. if adding Chinese patterns.
UNSEGMENTED_LANGUAGES = {"JA"}

# Categories are explicit for each language. New phrases are additional
# strings in the corresponding list. New languages may implement only a subset of
# the categories. Category names must exist in SCORES.
SEARCH_PATTERNS = {
    'DE': {
        'Registration completed': [
            'registrierung erfolgreich',
            'registrierung abgeschlossen',
            'konto wurde erstellt',
            'konto erstellt',
            'benutzerkonto erstellt',
            'danke für deine registrierung',
            'vielen dank für ihre registrierung',
            'anmeldebestätigung',
        ],
        'Activation/verification': [
            'e mail adresse bestätigen',
            'e mail bestätigen',
            'bestätige deine e mail',
            'bestätigen sie ihre e mail',
            'konto aktivieren',
            'aktiviere dein konto',
            'aktivierungslink',
            'bestätigungslink',
        ],
        'Password reset': [
            'passwort zurücksetzen',
            'passwort ändern',
            'passwort vergessen',
            'passwortänderung',
            'neues passwort',
        ],
        'Login/security': [
            'neue anmeldung',
            'neuer login',
            'sicherheitswarnung',
            'anmeldebenachrichtigung',
            'erfolgreich angemeldet',
            'anmeldung erkannt',
            'anmeldung von einem neuen gerät',
        ],
        'Welcome': [
            'willkommen',
            'herzlich willkommen',
        ],
        'Order/invoice': [
            'bestellbestätigung',
            'bestellung bestätigt',
            'rechnung',
            'zahlungsbestätigung',
            'buchungsbestätigung',
        ],
        'Membership/subscription': [
            'mitgliedschaft bestätigt',
            'deine mitgliedschaft',
            'ihre mitgliedschaft',
            'dein abonnement',
            'ihr abonnement',
            'abo verlängert',
            'abonnement verlängert',
            'abonnement bestätigt',
        ],
        'Privacy/terms': [
            'datenschutzerklärung',
            'nutzungsbedingungen',
            'allgemeine geschäftsbedingungen',
        ],
        'Newsletter': [
            'newsletter',
            'abbestellen',
            'vom newsletter abmelden',
        ],
        'Guest order': [
            'als gast bestellt',
            'gastbestellung',
            'bestellung als gast',
            'gastkonto',
        ],
        'Account closure reported': [
            'konto wurde gelöscht',
            'konto ist gelöscht',
            'benutzerkonto wurde gelöscht',
            'kontolöschung abgeschlossen',
            'konto wurde geschlossen',
            'account wurde gelöscht',
            'konto erfolgreich gelöscht',
        ],
        'Deletion requested': [
            'löschanfrage erhalten',
            'antrag auf kontolöschung',
            'konto zur löschung vorgemerkt',
            'konto löschen angefragt',
        ],
    },
    'EN': {
        'Registration completed': [
            'registration successful',
            'registration complete',
            'registration completed',
            'account created',
            'account has been created',
            'account was created',
            'thank you for registering',
            'thanks for registering',
            'thanks for signing up',
            'welcome to your new account',
        ],
        'Activation/verification': [
            'verify your email',
            'verify your e mail',
            'confirm your email',
            'confirm your e mail',
            'verify your account',
            'activate your account',
            'email verification',
            'email confirmation',
            'confirmation link',
            'activation link',
        ],
        'Password reset': [
            'password reset',
            'reset your password',
            'password change',
            'change your password',
            'forgot your password',
            'password recovery',
        ],
        'Login/security': [
            'new sign in',
            'new login',
            'security alert',
            'successful login',
            'signed in from a new device',
            'new device sign in',
            'login detected',
        ],
        'Welcome': [
            'welcome',
            'welcome aboard',
        ],
        'Order/invoice': [
            'order confirmation',
            'order confirmed',
            'invoice',
            'payment confirmation',
            'booking confirmation',
            'receipt',
        ],
        'Membership/subscription': [
            'your subscription',
            'subscription confirmed',
            'subscription renewal',
            'membership confirmed',
            'your membership',
            'subscription renewed',
        ],
        'Privacy/terms': [
            'privacy policy',
            'terms of service',
            'terms and conditions',
        ],
        'Newsletter': [
            'newsletter',
            'unsubscribe',
            'mailing list',
        ],
        'Guest order': [
            'guest checkout',
            'ordered as a guest',
            'guest order',
            'purchase as a guest',
        ],
        'Account closure reported': [
            'account has been deleted',
            'account was deleted',
            'account deleted successfully',
            'account has been closed',
            'account closure confirmed',
            'account deletion complete',
            'account successfully deleted',
        ],
        'Deletion requested': [
            'account deletion requested',
            'deletion request received',
            'account scheduled for deletion',
            'request to delete your account',
        ],
    },
    'FR': {
        'Registration completed': [
            'inscription réussie',
            'inscription terminée',
            'compte créé',
            'votre compte a été créé',
            'merci pour votre inscription',
        ],
        'Activation/verification': [
            'confirmez votre adresse e mail',
            'confirmez votre adresse email',
            'vérifiez votre adresse e mail',
            'vérifiez votre adresse email',
            'activez votre compte',
            'confirmation de votre adresse',
            'validation de votre compte',
        ],
        'Password reset': [
            'réinitialiser votre mot de passe',
            'réinitialisation du mot de passe',
            'mot de passe oublié',
            'modifier votre mot de passe',
        ],
        'Login/security': [
            'nouvelle connexion',
            'alerte de sécurité',
            'connexion réussie',
            'connexion depuis un nouvel appareil',
        ],
        'Welcome': [
            'bienvenue',
        ],
        'Order/invoice': [
            'confirmation de commande',
            'commande confirmée',
            'facture',
            'confirmation de paiement',
            'confirmation de réservation',
        ],
        'Membership/subscription': [
            'votre abonnement',
            'abonnement renouvelé',
            'abonnement confirmé',
            'votre adhésion',
        ],
        'Privacy/terms': [
            'politique de confidentialité',
            'conditions d utilisation',
            'conditions générales',
        ],
        'Newsletter': [
            'newsletter',
            'lettre d information',
            'se désabonner',
            'désinscription',
        ],
        'Guest order': [
            'commande en tant qu invité',
            'achat en tant qu invité',
            'commande invité',
        ],
        'Account closure reported': [
            'votre compte a été supprimé',
            'compte supprimé avec succès',
            'votre compte a été fermé',
            'suppression du compte confirmée',
        ],
        'Deletion requested': [
            'demande de suppression reçue',
            'demande de suppression de compte',
        ],
    },
    'ES': {
        'Registration completed': [
            'registro completado',
            'registro exitoso',
            'cuenta creada',
            'tu cuenta ha sido creada',
            'su cuenta ha sido creada',
            'gracias por registrarte',
            'gracias por registrarse',
        ],
        'Activation/verification': [
            'verifica tu correo electrónico',
            'confirma tu correo electrónico',
            'verifique su correo electrónico',
            'confirme su correo electrónico',
            'activa tu cuenta',
            'activar tu cuenta',
            'activa tu cuenta',
            'verificación de correo',
        ],
        'Password reset': [
            'restablecer tu contraseña',
            'restablecimiento de contraseña',
            'cambiar tu contraseña',
            'contraseña olvidada',
        ],
        'Login/security': [
            'nuevo inicio de sesión',
            'alerta de seguridad',
            'inicio de sesión correcto',
            'inicio de sesión desde un nuevo dispositivo',
        ],
        'Welcome': [
            'bienvenido',
            'bienvenida',
        ],
        'Order/invoice': [
            'confirmación de pedido',
            'pedido confirmado',
            'factura',
            'confirmación de pago',
            'confirmación de reserva',
        ],
        'Membership/subscription': [
            'tu suscripción',
            'su suscripción',
            'suscripción renovada',
            'suscripción confirmada',
            'tu membresía',
        ],
        'Privacy/terms': [
            'política de privacidad',
            'términos de servicio',
            'términos y condiciones',
        ],
        'Newsletter': [
            'boletín',
            'newsletter',
            'cancelar la suscripción al boletín',
            'darse de baja',
        ],
        'Guest order': [
            'pedido como invitado',
            'compra como invitado',
            'comprar como invitado',
        ],
        'Account closure reported': [
            'tu cuenta ha sido eliminada',
            'su cuenta ha sido eliminada',
            'cuenta eliminada correctamente',
            'cuenta cerrada correctamente',
        ],
        'Deletion requested': [
            'solicitud de eliminación recibida',
            'solicitud de eliminación de cuenta',
        ],
    },
    'IT': {
        'Registration completed': [
            'registrazione completata',
            'registrazione avvenuta con successo',
            'account creato',
            'il tuo account è stato creato',
            'grazie per esserti registrato',
        ],
        'Activation/verification': [
            'conferma il tuo indirizzo email',
            'conferma il tuo indirizzo e mail',
            'verifica il tuo indirizzo email',
            'attiva il tuo account',
            'attivazione account',
        ],
        'Password reset': [
            'reimposta la password',
            'reimpostazione della password',
            'password dimenticata',
            'modifica della password',
        ],
        'Login/security': [
            'nuovo accesso',
            'avviso di sicurezza',
            'accesso riuscito',
            'accesso da un nuovo dispositivo',
        ],
        'Welcome': [
            'benvenuto',
            'benvenuta',
        ],
        'Order/invoice': [
            'conferma ordine',
            'conferma dell ordine',
            'fattura',
            'conferma di pagamento',
            'conferma della prenotazione',
        ],
        'Membership/subscription': [
            'il tuo abbonamento',
            'abbonamento rinnovato',
            'abbonamento confermato',
        ],
        'Privacy/terms': [
            'informativa sulla privacy',
            'termini di servizio',
            'termini e condizioni',
        ],
        'Newsletter': [
            'newsletter',
            'annulla iscrizione',
            'annullare l iscrizione',
        ],
        'Guest order': [
            'ordine come ospite',
            'acquisto come ospite',
        ],
        'Account closure reported': [
            'il tuo account è stato eliminato',
            'account eliminato con successo',
            'account chiuso con successo',
        ],
        'Deletion requested': [
            'richiesta di eliminazione dell account',
            'richiesta di cancellazione ricevuta',
        ],
    },
    'PT': {
        'Registration completed': [
            'registo concluído',
            'cadastro concluído',
            'cadastro realizado com sucesso',
            'conta criada',
            'a sua conta foi criada',
            'sua conta foi criada',
            'obrigado por se registar',
            'obrigado por se cadastrar',
        ],
        'Activation/verification': [
            'confirme o seu email',
            'confirme seu e mail',
            'verifique seu email',
            'verifique seu endereço de e mail',
            'ative sua conta',
            'ativar a sua conta',
        ],
        'Password reset': [
            'redefinir sua senha',
            'redefinição de senha',
            'repor a palavra passe',
            'alterar a palavra passe',
            'esqueceu a senha',
        ],
        'Login/security': [
            'novo login',
            'novo início de sessão',
            'alerta de segurança',
            'início de sessão bem sucedido',
            'login de um novo dispositivo',
        ],
        'Welcome': [
            'bem vindo',
            'bem vinda',
        ],
        'Order/invoice': [
            'confirmação de pedido',
            'confirmação da encomenda',
            'fatura',
            'confirmação de pagamento',
            'confirmação de reserva',
        ],
        'Membership/subscription': [
            'sua assinatura',
            'a sua subscrição',
            'assinatura renovada',
            'subscrição confirmada',
        ],
        'Privacy/terms': [
            'política de privacidade',
            'termos de serviço',
            'termos e condições',
        ],
        'Newsletter': [
            'newsletter',
            'boletim informativo',
            'cancelar inscrição',
        ],
        'Guest order': [
            'compra como visitante',
            'pedido como convidado',
            'compra como convidado',
        ],
        'Account closure reported': [
            'sua conta foi excluída',
            'a sua conta foi eliminada',
            'conta excluída com sucesso',
            'conta encerrada com sucesso',
        ],
        'Deletion requested': [
            'pedido de eliminação recebido',
            'solicitação de exclusão da conta',
        ],
    },
    'NL': {
        'Registration completed': [
            'registratie voltooid',
            'registratie geslaagd',
            'account aangemaakt',
            'je account is aangemaakt',
            'bedankt voor je registratie',
        ],
        'Activation/verification': [
            'bevestig je e mailadres',
            'bevestig uw e mailadres',
            'verifieer je e mailadres',
            'activeer je account',
            'account activeren',
        ],
        'Password reset': [
            'wachtwoord opnieuw instellen',
            'wachtwoord wijzigen',
            'wachtwoord vergeten',
        ],
        'Login/security': [
            'nieuwe aanmelding',
            'nieuwe login',
            'beveiligingswaarschuwing',
            'succesvol ingelogd',
            'inloggen vanaf een nieuw apparaat',
        ],
        'Welcome': [
            'welkom',
        ],
        'Order/invoice': [
            'bestelbevestiging',
            'orderbevestiging',
            'factuur',
            'betalingsbevestiging',
            'boekingsbevestiging',
        ],
        'Membership/subscription': [
            'je abonnement',
            'uw abonnement',
            'abonnement verlengd',
            'lidmaatschap bevestigd',
        ],
        'Privacy/terms': [
            'privacybeleid',
            'algemene voorwaarden',
            'servicevoorwaarden',
        ],
        'Newsletter': [
            'nieuwsbrief',
            'afmelden voor de nieuwsbrief',
        ],
        'Guest order': [
            'bestelling als gast',
            'afrekenen als gast',
        ],
        'Account closure reported': [
            'je account is verwijderd',
            'uw account is verwijderd',
            'account succesvol verwijderd',
            'account is gesloten',
        ],
        'Deletion requested': [
            'verzoek tot verwijdering van je account',
            'verwijderingsverzoek ontvangen',
        ],
    },
    'PL': {
        'Registration completed': [
            'rejestracja zakończona',
            'rejestracja zakończona pomyślnie',
            'konto zostało utworzone',
            'dziękujemy za rejestrację',
            'twoje konto zostało utworzone',
        ],
        'Activation/verification': [
            'potwierdź swój adres e mail',
            'potwierdź adres e mail',
            'zweryfikuj adres e mail',
            'aktywuj konto',
            'aktywacja konta',
        ],
        'Password reset': [
            'zresetuj hasło',
            'resetowanie hasła',
            'zmiana hasła',
            'zapomniane hasło',
        ],
        'Login/security': [
            'nowe logowanie',
            'alert bezpieczeństwa',
            'pomyślne logowanie',
            'logowanie z nowego urządzenia',
        ],
        'Welcome': [
            'witamy',
            'witaj',
        ],
        'Order/invoice': [
            'potwierdzenie zamówienia',
            'faktura',
            'potwierdzenie płatności',
            'potwierdzenie rezerwacji',
        ],
        'Membership/subscription': [
            'twoja subskrypcja',
            'subskrypcja odnowiona',
            'subskrypcja potwierdzona',
            'twoje członkostwo',
        ],
        'Privacy/terms': [
            'polityka prywatności',
            'warunki korzystania z usług',
            'regulamin',
        ],
        'Newsletter': [
            'newsletter',
            'biuletyn',
            'wypisz się z newslettera',
        ],
        'Guest order': [
            'zamówienie jako gość',
            'zakup jako gość',
        ],
        'Account closure reported': [
            'twoje konto zostało usunięte',
            'konto zostało usunięte',
            'konto zostało zamknięte',
        ],
        'Deletion requested': [
            'wniosek o usunięcie konta',
            'otrzymaliśmy prośbę o usunięcie konta',
        ],
    },
    'TR': {
        'Registration completed': [
            'kayıt tamamlandı',
            'kaydınız tamamlandı',
            'hesabınız oluşturuldu',
            'hesap oluşturuldu',
            'kayıt olduğunuz için teşekkür ederiz',
        ],
        'Activation/verification': [
            'e posta adresinizi doğrulayın',
            'e postanızı doğrulayın',
            'hesabınızı etkinleştirin',
            'hesabınızı doğrulayın',
            'e posta doğrulama',
        ],
        'Password reset': [
            'şifrenizi sıfırlayın',
            'şifre sıfırlama',
            'şifrenizi değiştirin',
            'şifremi unuttum',
        ],
        'Login/security': [
            'yeni oturum açma',
            'yeni giriş',
            'güvenlik uyarısı',
            'başarılı giriş',
            'yeni cihazdan giriş',
        ],
        'Welcome': [
            'hoş geldiniz',
        ],
        'Order/invoice': [
            'sipariş onayı',
            'fatura',
            'ödeme onayı',
            'rezervasyon onayı',
        ],
        'Membership/subscription': [
            'aboneliğiniz',
            'abonelik yenilendi',
            'abonelik onayı',
            'üyeliğiniz',
        ],
        'Privacy/terms': [
            'gizlilik politikası',
            'hizmet şartları',
            'kullanım koşulları',
        ],
        'Newsletter': [
            'bülten',
            'abonelikten çık',
        ],
        'Guest order': [
            'misafir olarak sipariş',
            'misafir olarak satın al',
        ],
        'Account closure reported': [
            'hesabınız silindi',
            'hesabınız başarıyla silindi',
            'hesabınız kapatıldı',
        ],
        'Deletion requested': [
            'hesap silme talebi',
            'silme talebiniz alındı',
        ],
    },
    'SV': {
        'Registration completed': [
            'registrering slutförd',
            'ditt konto har skapats',
            'kontot har skapats',
            'tack för din registrering',
        ],
        'Activation/verification': [
            'bekräfta din e postadress',
            'verifiera din e postadress',
            'aktivera ditt konto',
        ],
        'Password reset': [
            'återställ ditt lösenord',
            'återställ lösenord',
            'glömt lösenord',
            'ändra lösenord',
        ],
        'Login/security': [
            'ny inloggning',
            'säkerhetsvarning',
            'inloggning lyckades',
            'inloggning från en ny enhet',
        ],
        'Welcome': [
            'välkommen',
        ],
        'Order/invoice': [
            'orderbekräftelse',
            'faktura',
            'betalningsbekräftelse',
            'bokningsbekräftelse',
        ],
        'Membership/subscription': [
            'din prenumeration',
            'prenumeration förnyad',
            'ditt medlemskap',
        ],
        'Privacy/terms': [
            'integritetspolicy',
            'användarvillkor',
        ],
        'Newsletter': [
            'nyhetsbrev',
            'avregistrera',
        ],
        'Guest order': [
            'beställning som gäst',
            'köp som gäst',
        ],
        'Account closure reported': [
            'ditt konto har raderats',
            'ditt konto har stängts',
            'kontot har raderats',
        ],
        'Deletion requested': [
            'begäran om att radera ditt konto',
            'begäran om radering mottagen',
        ],
    },
    'JA': {
        'Registration completed': [
            '登録が完了しました',
            'アカウントが作成されました',
            'ご登録ありがとうございます',
            '会員登録完了',
        ],
        'Activation/verification': [
            'メールアドレスを確認',
            'メールアドレスの確認',
            'メールアドレス認証',
            'アカウントを有効化',
            '認証コード',
        ],
        'Password reset': [
            'パスワードのリセット',
            'パスワードをリセット',
            'パスワード再設定',
        ],
        'Login/security': [
            '新しいログイン',
            'セキュリティ警告',
            '新しい端末からのログイン',
            'ログイン通知',
        ],
        'Welcome': [
            'ようこそ',
        ],
        'Order/invoice': [
            '注文確認',
            'ご注文確認',
            '請求書',
            '支払い確認',
            '予約確認',
        ],
        'Membership/subscription': [
            'サブスクリプション更新',
            '定期購入',
            '会員登録更新',
        ],
        'Privacy/terms': [
            'プライバシーポリシー',
            '利用規約',
        ],
        'Newsletter': [
            'ニュースレター',
            '配信停止',
        ],
        'Guest order': [
            'ゲストとして注文',
            'ゲスト購入',
        ],
        'Account closure reported': [
            'アカウントが削除されました',
            'アカウントを削除しました',
            'アカウント削除完了',
        ],
        'Deletion requested': [
            'アカウント削除リクエスト',
            'アカウント削除申請',
        ],
    },
}

# ----- 2. Technical filters and domain grouping -----
# These regular expressions are for parsing, not account classification.
DOMAIN_PATTERN = '(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$'
EMAIL_PATTERN = "^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+$"
NORMALIZE_PATTERN = r"[^\w]+"
HTML_EXCLUDE_PATTERN = r"<(script|style|blockquote)\b[^>]*>.*?</\1\s*>"
HTML_TAG_PATTERN = r"<[^>]*>"
QUOTED_REPLY_PATTERN = r"(?im)^\s*(?:-{2,}\s*(?:original message|ursprüngliche nachricht)|on .+ wrote:|am .+ schrieb .+:)"
DOMAIN_SPLIT_PATTERN = r"\s*[|;,]\s*"
LIMIT = 384 * 1024
BODY_LIMIT = 8000
PREFIXES = {"mail","email","e-mail","mailer","news","newsletter","notifications","notification","notify",
            "accounts","account","login","auth","security","support","info","service","billing","orders","receipts","www","noreply","no-reply","reply","shop"}
MULTISUFFIX = {"co.uk","org.uk","ac.uk","com.au","net.au","co.nz","co.jp","com.br","com.mx","co.in","com.tr","com.sg","com.hk","co.za","com.pl"}
FINDER_SHARED_DOMAINS = {"gmail.com","googlemail.com","outlook.com","hotmail.com","gmx.de","gmx.net","yahoo.com","icloud.com","mailchimp.com","sendgrid.net","amazonses.com","mailgun.org","mailgun.net","onmicrosoft.com","github.io","wordpress.com","blogspot.com","wixsite.com","cloudfront.net","shopify.com","myshopify.com"}
LABELS = {"amazon.de":"Amazon","amazon.com":"Amazon","google.com":"Google","googlemail.com":"Googlemail (shared domain)","gmail.com":"Gmail (shared domain)","microsoft.com":"Microsoft","apple.com":"Apple","paypal.com":"PayPal","spotify.com":"Spotify","netflix.com":"Netflix","steampowered.com":"Steam","github.com":"GitHub","dropbox.com":"Dropbox","zalando.de":"Zalando","ebay.de":"eBay","ebay.com":"eBay"}

# JDM enrichment treats shared domains conservatively.
JDM_SHARED_DOMAINS = {
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com",
    "yahoo.com", "yahoo.de", "icloud.com", "me.com", "gmx.de", "gmx.net",
    "gmx.com", "web.de", "proton.me", "protonmail.com", "t-online.de",
    "aol.com", "sendgrid.net", "mailchimp.com", "mailgun.org", "mailgun.net",
    "amazonses.com", "onmicrosoft.com", "github.io", "wordpress.com",
    "blogspot.com", "myshopify.com", "wixsite.com", "cloudfront.net",
}
PUBLIC_SUFFIXES = {"co.uk", "org.uk", "ac.uk", "gov.uk", "com.au",
                   "net.au", "org.au", "co.nz", "co.jp", "com.br",
                   "com.mx", "co.in", "com.tr", "com.sg", "com.hk",
                   "co.za", "com.pl"}
DIFFICULTY = {
    "easy": "Easy", "medium": "Medium",
    "hard": "Hard", "limited": "Limited",
    "impossible": "Practically impossible (per JDM)",
}


# ----- 3. CSV column order -----
# Use column names exactly as they appear in the CSV header.
# Without explicit column selection, unlisted columns are appended.
# Finder: unknown or duplicate names raise an error.
FINDER_COLUMN_ORDER = [
    "Domain Group / Sender Domain",
    "Service (Suggested)",
    "Original Sender Domains",
    "Score",
    "Evidence Strength",
    "Messages",
    "First Contact",
    "Last Contact",
    "First Registration Evidence (Subject)",
    "Last Closure Evidence (Subject)",
    "Status Hint",
    "Evidence Categories",
    "Languages (Matched Patterns)",
    "Source File No.",
    "Account Confirmed",
    "Decision",
    "Notes",
]

# JDM: [] preserves input column order and appends JDM columns.
# Example: put these columns first; all others are retained:
# JDM_COLUMN_ORDER = ["JDM Service (Suggested)", "Domain Group / Sender Domain",
#                     "Sender Domain", "Score", "JDM Deletion URL", "Decision"]
# Unavailable names are ignored here to accommodate older CSV schemas.
JDM_COLUMN_ORDER = []

# ----- 4. CSV column selection -----
# None = export all columns (order = *_COLUMN_ORDER).
# A list = export exactly these columns in the listed order.
# Example:
# FINDER_OUTPUT_COLUMNS = ["Domain Group / Sender Domain", "Score",
#                           "Service (Suggested)", "Decision", "Notes"]
FINDER_OUTPUT_COLUMNS = None
JDM_OUTPUT_COLUMNS = None

# Optionally exclude individual columns without writing a complete selection.
# The exclusion list also applies to an explicit selection.
# Example: FINDER_EXCLUDE_COLUMNS = ["Source File No.", "Languages (Matched Patterns)"]
FINDER_EXCLUDE_COLUMNS = []
JDM_EXCLUDE_COLUMNS = []

# For later JDM enrichment, keep at least Domain Group / Sender Domain,
# Sender Domain or Original Sender Domains in the export.
# Original Sender Domains retain the most precise matching evidence.

# ----- 5. JustDeleteMe: automatic one-time download -----
# Only if the local database is missing. Existing files are never replaced.
# False or the --offline CLI option prevents network access.
JDM_PREFERRED_LANGUAGE = "en"  # Default instructions/URLs; set e.g. "de" for localised JDM content.
JDM_AUTO_DOWNLOAD = True
JDM_DATABASE_URL = "https://raw.githubusercontent.com/jdm-contrib/jdm/master/_data/sites.json"
JDM_DOWNLOAD_TIMEOUT_SECONDS = 30
JDM_DOWNLOAD_LIMIT_BYTES = 64 * 1024 * 1024


def ordered_columns(available, preferred, strict=False):
    """Reorder available columns without removing columns or data."""
    available = list(available)
    if not isinstance(preferred, (list, tuple)) or any(not isinstance(x, str) or not x for x in preferred):
        raise ValueError("Column order must be a list of non-empty column names.")
    if len(set(preferred)) != len(preferred):
        raise ValueError("Duplicate column names in the configured order.")
    if len(set(available)) != len(available):
        raise ValueError("Duplicate column names in the CSV schema.")
    unknown = [x for x in preferred if x not in available]
    if strict and unknown:
        raise ValueError("Unknown columns in the configuration: " + ", ".join(unknown))
    front = [x for x in preferred if x in available]
    return front + [x for x in available if x not in front]


def select_columns(available, preferred, include=None, exclude=(), strict=False):
    """Select and order output columns without modifying omitted data."""
    available = list(available)
    if include is None:
        columns = ordered_columns(available, preferred, strict=strict)
    else:
        # Explicit selection is always strict so typos are not hidden.
        ordered_columns(available, include, strict=True)
        columns = list(include)
    ordered_columns(available, exclude, strict=strict)
    columns = [h for h in columns if h not in exclude]
    if not columns:
        raise ValueError("No CSV columns selected. Keep at least one column.")
    return columns
